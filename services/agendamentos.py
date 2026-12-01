"""Regras de negócio de agendamento (cliente, barbeiro e administrador)."""

from datetime import datetime, time, timedelta

import config

from services.agenda import (
    NOS_DIAS,
    buscar_ocupacoes,
    descrever_dias,
    dias_de_atendimento,
    buscar_periodos_trabalho,
    escolher_barbeiro_sem_preferencia,
    esta_no_expediente,
    gerar_horarios_disponiveis,
    juntar_horarios_livres,
)
from services.cancelamento_cliente import novo_link_e_codigo
from services.erros import ErroNegocio
from services.permissoes import exigir_dono_do_registro
from services.validacoes import (
    SEM_PREFERENCIA,
    dia_semana_banco,
    STATUS_ATIVOS,
    STATUS_OCUPAM_HORARIO,
    agora_local,
    converter_data,
    converter_horario,
    nome_forma_pagamento,
    validar_barbeiro_escolhido,
    validar_data_agendamento,
    validar_forma_pagamento,
    validar_ids_servicos,
    validar_id_positivo,
    validar_inicio_balcao,
    validar_inicio_futuro,
    validar_motivo,
    validar_nome,
    validar_telefone,
    validar_telefone_opcional,
    validar_transicao_status,
)
from services.whatsapp import (
    link_de_cancelamento,
    montar_link_whatsapp,
    montar_mensagem_cancelamento,
    montar_mensagem_confirmacao,
)


def buscar_barbeiro_ativo(cursor, barbeiro_id, bloquear=False):
    """Barbeiro precisa existir e estar ativo (RN12).

    Com `bloquear=True` a linha do barbeiro fica travada (FOR UPDATE) até o
    commit. Assim, dois clientes que confirmam o mesmo horário ao mesmo tempo
    são atendidos um de cada vez e o segundo recebe "horário ocupado" (RN04).
    """
    sql = "SELECT id, nome FROM barbeiros WHERE id = %s AND ativo = 1"
    if bloquear:
        sql += " FOR UPDATE"
    cursor.execute(sql, (barbeiro_id,))
    barbeiro = cursor.fetchone()
    if not barbeiro:
        raise ErroNegocio("Barbeiro não encontrado ou inativo.", 404)
    return barbeiro


def buscar_servicos_ativos(cursor, ids_servicos):
    """Todos os serviços escolhidos precisam existir e estar ativos (RN12)."""
    marcadores = ",".join(["%s"] * len(ids_servicos))
    cursor.execute(
        f"""
        SELECT id, nome, preco_centavos, duracao_minutos
        FROM servicos
        WHERE id IN ({marcadores}) AND ativo = 1
        ORDER BY nome
        """,
        ids_servicos,
    )
    servicos = cursor.fetchall()
    if len(servicos) != len(ids_servicos):
        raise ErroNegocio("Um ou mais serviços não foram encontrados ou estão inativos.", 404)
    return servicos


# ----------------------------------------------------------------------
# Cliente
# ----------------------------------------------------------------------

def listar_ids_barbeiros_ativos(cursor, bloquear=False):
    """Barbeiros ativos em ordem de id. Com `bloquear=True` as linhas ficam
    travadas até o commit (sempre na mesma ordem, para não dar deadlock)."""
    sql = "SELECT id, nome FROM barbeiros WHERE ativo = 1 ORDER BY id"
    if bloquear:
        sql += " FOR UPDATE"
    cursor.execute(sql)
    return cursor.fetchall()


def consultar_disponibilidade(cursor, parametros):
    barbeiro_id = validar_barbeiro_escolhido(parametros.get("barbeiro_id"))
    data_agendamento = converter_data(parametros.get("data"))
    ids_servicos = validar_ids_servicos(parametros.get("servico_ids"))
    validar_data_agendamento(data_agendamento)

    servicos = buscar_servicos_ativos(cursor, ids_servicos)
    duracao_total = sum(servico["duracao_minutos"] for servico in servicos)
    agora = agora_local()
    resposta = {
        "barbeiro_id": barbeiro_id,
        "data": data_agendamento.isoformat(),
        "duracao_total_minutos": duracao_total,
        "aberto": True,
        "aviso": None,
        "horarios": [],
    }

    # RN37 - dia em que a barbearia (ou o barbeiro escolhido) não atende:
    # a tela mostra o aviso e não mostra horários nem o resumo.
    dia = dia_semana_banco(data_agendamento)
    dias_barbearia = dias_de_atendimento(cursor)
    if dia not in dias_barbearia:
        resposta["aberto"] = False
        resposta["aviso"] = (
            f"A {config.NOME_EMPRESA} não abre {NOS_DIAS[dia]}. "
            f"Atendemos de {descrever_dias(dias_barbearia)}: escolha outro dia."
        )
        return resposta
    if barbeiro_id != SEM_PREFERENCIA:
        barbeiro = buscar_barbeiro_ativo(cursor, barbeiro_id)
        dias_barbeiro = dias_de_atendimento(cursor, barbeiro_id)
        if dia not in dias_barbeiro:
            resposta["aberto"] = False
            resposta["aviso"] = (
                f"{barbeiro['nome']} não atende {NOS_DIAS[dia]}. "
                "Escolha outro dia ou outro barbeiro."
            )
            return resposta

    if barbeiro_id == SEM_PREFERENCIA:
        # RF14 - horários em que pelo menos um barbeiro está livre
        horarios = juntar_horarios_livres(
            gerar_horarios_disponiveis(
                cursor, barbeiro["id"], data_agendamento, duracao_total, agora
            )
            for barbeiro in listar_ids_barbeiros_ativos(cursor)
        )
    else:
        horarios = gerar_horarios_disponiveis(
            cursor, barbeiro_id, data_agendamento, duracao_total, agora
        )
    resposta["horarios"] = horarios
    if not horarios:
        resposta["aviso"] = (
            "Não há mais horários livres hoje. Escolha outro dia."
            if data_agendamento == agora.date()
            else "Não há horários livres nesta data. Escolha outro dia."
        )
    return resposta


def _motivo_indisponivel(cursor, barbeiro_id, data_agendamento, inicio, fim):
    """Confere RN03, RN04 e RN05 para um barbeiro. Devolve None se ele está
    livre, ou o erro que explica por que não está."""
    periodos = buscar_periodos_trabalho(cursor, barbeiro_id, data_agendamento)
    if not esta_no_expediente(inicio, fim, periodos):
        return ErroNegocio("O horário escolhido está fora do expediente do barbeiro.", 422)
    agendamentos, bloqueios = buscar_ocupacoes(cursor, barbeiro_id, inicio, fim)
    if bloqueios:
        return ErroNegocio("O horário escolhido está bloqueado na agenda.", 409)
    if agendamentos:
        return ErroNegocio("O horário escolhido acabou de ser ocupado. Escolha outro.", 409)
    return None


def _contar_atendimentos_no_dia(cursor, barbeiro_id, data_agendamento):
    inicio_dia = datetime.combine(data_agendamento, time.min)
    cursor.execute(
        f"""
        SELECT COUNT(*) AS total FROM agendamentos
        WHERE barbeiro_id = %s
          AND status IN ({",".join(["%s"] * len(STATUS_ATIVOS))})
          AND inicio >= %s AND inicio < %s
        """,
        (barbeiro_id, *STATUS_ATIVOS, inicio_dia, inicio_dia + timedelta(days=1)),
    )
    return int(cursor.fetchone()["total"])


def _escolher_barbeiro(cursor, barbeiro_id, data_agendamento, inicio, fim):
    """Devolve o barbeiro que vai atender, já com a linha travada (RN04).

    Barbeiro escolhido: confere se ele está livre.
    Sem preferência (RF14): aplica a RN23 entre todos os barbeiros ativos.
    """
    if barbeiro_id != SEM_PREFERENCIA:
        barbeiro = buscar_barbeiro_ativo(cursor, barbeiro_id, bloquear=True)
        erro = _motivo_indisponivel(cursor, barbeiro_id, data_agendamento, inicio, fim)
        if erro:
            raise erro
        return barbeiro

    candidatos = []
    for barbeiro in listar_ids_barbeiros_ativos(cursor, bloquear=True):
        livre = _motivo_indisponivel(
            cursor, barbeiro["id"], data_agendamento, inicio, fim
        ) is None
        candidatos.append({
            "id": barbeiro["id"],
            "nome": barbeiro["nome"],
            "livre": livre,
            "atendimentos_no_dia": (
                _contar_atendimentos_no_dia(cursor, barbeiro["id"], data_agendamento)
                if livre else 0
            ),
        })
    escolhido = escolher_barbeiro_sem_preferencia(candidatos)
    if not escolhido:
        raise ErroNegocio(
            "Nenhum barbeiro está livre nesse horário. Escolha outro.", 409
        )
    return {"id": escolhido["id"], "nome": escolhido["nome"]}


def criar_agendamento(conexao, cursor, dados):
    """Valida tudo no servidor (regra geral 7) e grava em uma única transação."""
    if not isinstance(dados, dict):
        raise ErroNegocio("Envie os dados do agendamento em JSON.")

    cliente = dados.get("cliente") or {}
    nome = validar_nome(cliente.get("nome"))
    telefone = validar_telefone(cliente.get("telefone"))
    barbeiro_id = validar_barbeiro_escolhido(dados.get("barbeiro_id"))
    data_agendamento = converter_data(dados.get("data"))
    horario = converter_horario(dados.get("horario"))
    ids_servicos = validar_ids_servicos(dados.get("servico_ids"))
    forma_pagamento = validar_forma_pagamento(dados.get("forma_pagamento"))  # RN31

    validar_data_agendamento(data_agendamento)                    # RN01, RN02
    inicio = datetime.combine(data_agendamento, horario)
    validar_inicio_futuro(inicio)                                 # RN01

    servicos = buscar_servicos_ativos(cursor, ids_servicos)
    duracao_total = sum(servico["duracao_minutos"] for servico in servicos)
    valor_total_centavos = sum(servico["preco_centavos"] for servico in servicos)
    fim = inicio + timedelta(minutes=duracao_total)

    # RN03, RN04, RN05 (e RN23 quando for "Sem preferência")
    barbeiro = _escolher_barbeiro(cursor, barbeiro_id, data_agendamento, inicio, fim)
    barbeiro_id = barbeiro["id"]

    # RN06 - cliente identificado pelo telefone (não duplica cadastro)
    cursor.execute("SELECT id FROM clientes WHERE telefone = %s FOR UPDATE", (telefone,))
    cliente_existente = cursor.fetchone()

    if cliente_existente:
        cliente_id = cliente_existente["id"]

        # RN09 - no máximo 1 agendamento ativo por cliente no mesmo dia
        inicio_dia = datetime.combine(data_agendamento, time.min)
        cursor.execute(
            f"""
            SELECT id FROM agendamentos
            WHERE cliente_id = %s
              AND status IN ({",".join(["%s"] * len(STATUS_ATIVOS))})
              AND inicio >= %s AND inicio < %s
            LIMIT 1
            """,
            (cliente_id, *STATUS_ATIVOS, inicio_dia, inicio_dia + timedelta(days=1)),
        )
        if cursor.fetchone():
            raise ErroNegocio(
                "Você já tem um agendamento ativo nesse dia. "
                "Para mudar o horário, entre em contato com a barbearia.",
                422,
            )

        cursor.execute("UPDATE clientes SET nome = %s WHERE id = %s", (nome, cliente_id))
    else:
        cursor.execute(
            "INSERT INTO clientes (nome, telefone) VALUES (%s, %s)", (nome, telefone)
        )
        cliente_id = cursor.lastrowid

    # RF21 - link secreto e código curto para o cliente cancelar sozinho
    token, codigo = novo_link_e_codigo(cursor)

    cursor.execute(
        """
        INSERT INTO agendamentos
            (cliente_id, barbeiro_id, inicio, fim, status, forma_pagamento,
             token_cancelamento, codigo_cliente)
        VALUES (%s, %s, %s, %s, 'AGENDADO', %s, %s, %s)
        """,
        (cliente_id, barbeiro_id, inicio, fim, forma_pagamento, token, codigo),
    )
    agendamento_id = cursor.lastrowid

    # RN11 - preço e duração ficam "congelados" no agendamento
    for servico in servicos:
        cursor.execute(
            """
            INSERT INTO agendamento_servicos
                (agendamento_id, servico_id, preco_centavos, duracao_minutos)
            VALUES (%s, %s, %s, %s)
            """,
            (agendamento_id, servico["id"], servico["preco_centavos"], servico["duracao_minutos"]),
        )

    conexao.commit()

    return {
        "id": agendamento_id,
        "cliente": {"id": cliente_id, "nome": nome, "telefone": telefone},
        "barbeiro": {"id": barbeiro["id"], "nome": barbeiro["nome"]},
        "servicos": [servico["nome"] for servico in servicos],
        "data": data_agendamento.isoformat(),
        "inicio": inicio.strftime("%H:%M"),
        "fim": fim.strftime("%H:%M"),
        "duracao_total_minutos": duracao_total,
        "valor_total_centavos": valor_total_centavos,
        "valor_total": valor_total_centavos / 100,
        "forma_pagamento": forma_pagamento,
        "forma_pagamento_nome": nome_forma_pagamento(forma_pagamento),
        "status": "AGENDADO",
        # RF21 / RN39 / RN40 - o celular guarda o token; o cliente guarda o código
        "token": token,
        "codigo": codigo,
        "link_cancelamento": link_de_cancelamento(token),
        "cancelamento_antecedencia_horas": config.CANCELAMENTO_ANTECEDENCIA_HORAS,
    }


# ----------------------------------------------------------------------
# Painel (barbeiro e administrador)
# ----------------------------------------------------------------------

def listar_agenda(cursor, de, ate, barbeiro_id=None):
    """RF07 / RF11 / RF16 - agenda de um dia ou de um período (de/ate incluídos).

    `barbeiro_id` já vem decidido por permissoes.barbeiro_da_consulta:
    para o barbeiro é sempre o próprio id; para o admin pode ser None (todos).
    """
    inicio_periodo = datetime.combine(de, time.min)
    fim_periodo = datetime.combine(ate + timedelta(days=1), time.min)
    filtro_barbeiro = "AND a.barbeiro_id = %s" if barbeiro_id else ""
    parametros = [inicio_periodo, fim_periodo]
    if barbeiro_id:
        parametros.append(barbeiro_id)

    cursor.execute(
        f"""
        SELECT
            a.id, a.inicio, a.fim, a.status, a.barbeiro_id, a.forma_pagamento,
            a.origem, a.motivo_cancelamento, a.cancelado_por,
            a.token_cancelamento, a.codigo_cliente,
            c.nome AS cliente, c.telefone,
            b.nome AS barbeiro,
            COALESCE(GROUP_CONCAT(s.nome ORDER BY s.nome SEPARATOR ', '), '') AS servicos,
            COALESCE(SUM(ags.preco_centavos), 0) AS total_centavos
        FROM agendamentos a
        JOIN clientes c ON c.id = a.cliente_id
        JOIN barbeiros b ON b.id = a.barbeiro_id
        LEFT JOIN agendamento_servicos ags ON ags.agendamento_id = a.id
        LEFT JOIN servicos s ON s.id = ags.servico_id
        WHERE a.inicio >= %s AND a.inicio < %s
          {filtro_barbeiro}
        GROUP BY a.id, a.inicio, a.fim, a.status, a.barbeiro_id, a.forma_pagamento,
                 a.origem, a.motivo_cancelamento, a.cancelado_por,
                 a.token_cancelamento, a.codigo_cliente, c.nome, c.telefone, b.nome
        ORDER BY a.inicio, b.nome
        """,
        parametros,
    )
    agendamentos = cursor.fetchall()
    agora = agora_local()
    for item in agendamentos:
        # Link para reenviar a confirmação (só faz sentido se já foi confirmado)
        item["whatsapp_link"] = (
            _link_confirmacao(item) if item["status"] == "CONFIRMADO" else None
        )
        # RN35 - cancelado pela barbearia que ainda ia acontecer: botão para
        # (re)avisar o cliente. Quem cancelou foi o cliente (RF21): não precisa.
        item["cancelado_pelo_cliente"] = item.pop("cancelado_por") == "CLIENTE"
        item["aviso_cancelamento_link"] = (
            _link_cancelamento(item)
            if item["status"] == "CANCELADO" and item["motivo_cancelamento"]
            and not item["cancelado_pelo_cliente"] and item["fim"] > agora else None
        )
        # O link e o código do cliente só vão dentro da mensagem do WhatsApp
        item.pop("token_cancelamento")
        item.pop("codigo_cliente")
        item["data"] = item["inicio"].date().isoformat()
        item["inicio"] = item["inicio"].strftime("%H:%M")
        item["fim"] = item["fim"].strftime("%H:%M")
        item["total_centavos"] = int(item["total_centavos"])
        item["total"] = item["total_centavos"] / 100
        item["forma_pagamento_nome"] = nome_forma_pagamento(item["forma_pagamento"])
    return {"de": de.isoformat(), "ate": ate.isoformat(), "agendamentos": agendamentos}


def _link_confirmacao(item):
    """RF09 - mensagem de confirmação, com o link e o código do cliente (RF21)."""
    mensagem = montar_mensagem_confirmacao(
        item["cliente"], item["inicio"], item["servicos"], item["barbeiro"],
        item.get("token_cancelamento"), item.get("codigo_cliente"),
    )
    return montar_link_whatsapp(item["telefone"], mensagem)


def _link_cancelamento(item):
    """RN35 - item precisa ter cliente, telefone, inicio, servicos, barbeiro
    e motivo_cancelamento. Sem telefone (balcão) não há link."""
    mensagem = montar_mensagem_cancelamento(
        item["cliente"], item["inicio"], item["servicos"] or "-",
        item["barbeiro"], item["motivo_cancelamento"],
    )
    return montar_link_whatsapp(item["telefone"], mensagem)


def _servicos_do_agendamento(cursor, agendamento_id):
    cursor.execute(
        """
        SELECT GROUP_CONCAT(s.nome ORDER BY s.nome SEPARATOR ', ') AS servicos
        FROM agendamento_servicos ags
        JOIN servicos s ON s.id = ags.servico_id
        WHERE ags.agendamento_id = %s
        """,
        (agendamento_id,),
    )
    return cursor.fetchone()["servicos"] or ""


def atualizar_status(conexao, cursor, usuario, agendamento_id, novo_status, motivo=None):
    """RF08 - muda o status (RN10) de um agendamento da agenda permitida (RN16).

    Ao CONFIRMAR, devolve o link do WhatsApp com a mensagem pronta (RF09, RN22).
    Ao CANCELAR, o motivo é obrigatório e volta o link do WhatsApp com o
    aviso de cancelamento para o cliente (RF20, RN35).
    """
    cursor.execute(
        """
        SELECT a.id, a.status, a.inicio, a.barbeiro_id, a.origem,
               a.token_cancelamento, a.codigo_cliente,
               c.nome AS cliente, c.telefone, b.nome AS barbeiro
        FROM agendamentos a
        JOIN clientes c ON c.id = a.cliente_id
        JOIN barbeiros b ON b.id = a.barbeiro_id
        WHERE a.id = %s
        FOR UPDATE
        """,
        (agendamento_id,),
    )
    agendamento = cursor.fetchone()
    if not agendamento:
        raise ErroNegocio("Agendamento não encontrado.", 404)

    exigir_dono_do_registro(usuario, agendamento["barbeiro_id"])   # RN16

    balcao_lancado_errado = (
        agendamento["origem"] == "BALCAO" and agendamento["status"] == "CONCLUIDO"
        and str(novo_status or "").upper() == "CANCELADO"
    )
    if balcao_lancado_errado:
        # RN33 - atendimento de balcão lançado errado pode ser cancelado (com
        # motivo), para não contar no relatório. Não há aviso: já aconteceu.
        novo_status = "CANCELADO"
    else:
        novo_status = validar_transicao_status(
            agendamento["status"], novo_status, agendamento["inicio"]
        )
    if novo_status == "CANCELADO":
        motivo = validar_motivo(motivo, "do cancelamento")          # RN35
        cursor.execute(
            "UPDATE agendamentos SET status = 'CANCELADO', motivo_cancelamento = %s, "
            "cancelado_por = 'BARBEARIA', cancelado_em = %s WHERE id = %s",
            (motivo, agora_local(), agendamento_id),
        )
    else:
        cursor.execute(
            "UPDATE agendamentos SET status = %s WHERE id = %s", (novo_status, agendamento_id)
        )

    resposta = {"id": agendamento_id, "status": novo_status, "whatsapp_link": None,
                "cliente": agendamento["cliente"], "tem_telefone": bool(agendamento["telefone"])}
    if novo_status in ("CONFIRMADO", "CANCELADO"):
        agendamento["servicos"] = _servicos_do_agendamento(cursor, agendamento_id)
    if novo_status == "CONFIRMADO":
        resposta["whatsapp_link"] = _link_confirmacao(agendamento)
    if novo_status == "CANCELADO":
        agendamento["motivo_cancelamento"] = motivo
        resposta["motivo_cancelamento"] = motivo
        if not balcao_lancado_errado:
            resposta["whatsapp_link"] = _link_cancelamento(agendamento)

    conexao.commit()
    return resposta


def atualizar_forma_pagamento(conexao, cursor, usuario, agendamento_id, forma):
    """RF18 - o barbeiro corrige a forma de pagamento se o cliente pagou de
    outro jeito (RN31). Só na própria agenda (RN16) e não em cancelados."""
    forma = validar_forma_pagamento(forma)
    cursor.execute(
        "SELECT id, status, barbeiro_id FROM agendamentos WHERE id = %s FOR UPDATE",
        (agendamento_id,),
    )
    agendamento = cursor.fetchone()
    if not agendamento:
        raise ErroNegocio("Agendamento não encontrado.", 404)
    exigir_dono_do_registro(usuario, agendamento["barbeiro_id"])   # RN16
    if agendamento["status"] == "CANCELADO":
        raise ErroNegocio("Não é possível mudar o pagamento de um agendamento cancelado.", 422)
    cursor.execute(
        "UPDATE agendamentos SET forma_pagamento = %s WHERE id = %s", (forma, agendamento_id)
    )
    conexao.commit()
    return {
        "id": agendamento_id,
        "forma_pagamento": forma,
        "forma_pagamento_nome": nome_forma_pagamento(forma),
    }


# ----------------------------------------------------------------------
# Atendimento de balcão (RF19) - cliente que chegou sem agendar
# ----------------------------------------------------------------------

def _primeiro_conflito(cursor, barbeiro_id, inicio, fim):
    """RN34 - outro atendimento do barbeiro (não cancelado) no mesmo horário."""
    cursor.execute(
        f"""
        SELECT a.inicio, a.fim, c.nome AS cliente
        FROM agendamentos a
        JOIN clientes c ON c.id = a.cliente_id
        WHERE a.barbeiro_id = %s
          AND a.status IN ({",".join(["%s"] * len(STATUS_OCUPAM_HORARIO))})
          AND a.inicio < %s AND a.fim > %s
        ORDER BY a.inicio
        LIMIT 1
        """,
        (barbeiro_id, *STATUS_OCUPAM_HORARIO, fim, inicio),
    )
    return cursor.fetchone()


def registrar_balcao(conexao, cursor, usuario, dados):
    """RF19 - registra um atendimento feito na hora, sem agendamento.

    RN33: o barbeiro registra só na própria agenda (RN16) e o admin em
    qualquer uma; nome, serviços e forma de pagamento são obrigatórios,
    o telefone é opcional; o horário já começou (até 30 dias para trás).
    Entra direto como CONCLUIDO, com origem BALCAO, e conta no relatório.
    RN34: não pode ficar por cima de outro atendimento do mesmo barbeiro.
    """
    if not isinstance(dados, dict):
        raise ErroNegocio("Envie os dados do atendimento em JSON.")

    if usuario["perfil"] == "ADMIN":
        if not dados.get("barbeiro_id"):
            raise ErroNegocio("Escolha o barbeiro que fez o atendimento.")
        barbeiro_id = validar_id_positivo(dados.get("barbeiro_id"), "Barbeiro")
    else:
        barbeiro_id = validar_id_positivo(dados.get("barbeiro_id") or usuario["id"], "Barbeiro")
    exigir_dono_do_registro(usuario, barbeiro_id)                    # RN16

    cliente = dados.get("cliente") or {}
    nome = validar_nome(cliente.get("nome"))
    telefone = validar_telefone_opcional(cliente.get("telefone"))
    ids_servicos = validar_ids_servicos(dados.get("servico_ids"))
    forma_pagamento = validar_forma_pagamento(dados.get("forma_pagamento"))
    inicio = datetime.combine(
        converter_data(dados.get("data")), converter_horario(dados.get("horario"))
    )
    validar_inicio_balcao(inicio)                                     # RN33

    barbeiro = buscar_barbeiro_ativo(cursor, barbeiro_id, bloquear=True)
    servicos = buscar_servicos_ativos(cursor, ids_servicos)
    duracao_total = sum(servico["duracao_minutos"] for servico in servicos)
    valor_total_centavos = sum(servico["preco_centavos"] for servico in servicos)
    fim = inicio + timedelta(minutes=duracao_total)

    conflito = _primeiro_conflito(cursor, barbeiro_id, inicio, fim)   # RN34
    if conflito:
        raise ErroNegocio(
            f"Esse horário já está com {conflito['cliente']} "
            f"({conflito['inicio'].strftime('%H:%M')} às {conflito['fim'].strftime('%H:%M')}). "
            "Se esse cliente não veio, cancele o agendamento dele (com o motivo) "
            "e registre de novo.",
            409,
        )

    # RN06 - com telefone, usa o cadastro que já existe; sem telefone, cria um novo
    cliente_id = None
    if telefone:
        cursor.execute("SELECT id FROM clientes WHERE telefone = %s FOR UPDATE", (telefone,))
        existente = cursor.fetchone()
        if existente:
            cliente_id = existente["id"]
            cursor.execute("UPDATE clientes SET nome = %s WHERE id = %s", (nome, cliente_id))
    if cliente_id is None:
        cursor.execute(
            "INSERT INTO clientes (nome, telefone) VALUES (%s, %s)", (nome, telefone)
        )
        cliente_id = cursor.lastrowid

    cursor.execute(
        """
        INSERT INTO agendamentos
            (cliente_id, barbeiro_id, inicio, fim, status, forma_pagamento, origem)
        VALUES (%s, %s, %s, %s, 'CONCLUIDO', %s, 'BALCAO')
        """,
        (cliente_id, barbeiro_id, inicio, fim, forma_pagamento),
    )
    agendamento_id = cursor.lastrowid
    for servico in servicos:                                          # RN11
        cursor.execute(
            """
            INSERT INTO agendamento_servicos
                (agendamento_id, servico_id, preco_centavos, duracao_minutos)
            VALUES (%s, %s, %s, %s)
            """,
            (agendamento_id, servico["id"], servico["preco_centavos"], servico["duracao_minutos"]),
        )
    conexao.commit()

    return {
        "id": agendamento_id,
        "cliente": nome,
        "barbeiro": barbeiro["nome"],
        "servicos": ", ".join(servico["nome"] for servico in servicos),
        "data": inicio.date().isoformat(),
        "inicio": inicio.strftime("%H:%M"),
        "fim": fim.strftime("%H:%M"),
        "valor_total": valor_total_centavos / 100,
        "forma_pagamento_nome": nome_forma_pagamento(forma_pagamento),
        "status": "CONCLUIDO",
        "origem": "BALCAO",
    }


# ----------------------------------------------------------------------
# Barbeiro inativado (RN36) - cancela o que ele tinha pela frente
# ----------------------------------------------------------------------

def _futuros_do_barbeiro(cursor, barbeiro_id, bloquear=False):
    sql = f"""
        SELECT a.id, a.inicio, c.nome AS cliente, c.telefone, b.nome AS barbeiro
        FROM agendamentos a
        JOIN clientes c ON c.id = a.cliente_id
        JOIN barbeiros b ON b.id = a.barbeiro_id
        WHERE a.barbeiro_id = %s
          AND a.status IN ({",".join(["%s"] * len(STATUS_ATIVOS))})
          AND a.inicio >= %s
        ORDER BY a.inicio
    """
    if bloquear:
        sql += " FOR UPDATE"
    cursor.execute(sql, (barbeiro_id, *STATUS_ATIVOS, agora_local()))
    return cursor.fetchall()


def contar_futuros_do_barbeiro(cursor, barbeiro_id):
    """Para o aviso antes de inativar: "tem X horários que serão cancelados"."""
    return len(_futuros_do_barbeiro(cursor, barbeiro_id))


def cancelar_futuros_do_barbeiro(cursor, barbeiro_id, motivo):
    """RN36 - cancela os horários futuros (agendados e confirmados) e devolve
    a lista de avisos com o link do WhatsApp de cada cliente.
    Não faz commit: faz parte da mesma transação que inativa o barbeiro."""
    avisos = []
    for item in _futuros_do_barbeiro(cursor, barbeiro_id, bloquear=True):
        cursor.execute(
            "UPDATE agendamentos SET status = 'CANCELADO', motivo_cancelamento = %s, "
            "cancelado_por = 'BARBEARIA', cancelado_em = %s WHERE id = %s",
            (motivo, agora_local(), item["id"]),
        )
        item["servicos"] = _servicos_do_agendamento(cursor, item["id"])
        item["motivo_cancelamento"] = motivo
        avisos.append({
            "id": item["id"],
            "cliente": item["cliente"],
            "data": item["inicio"].date().isoformat(),
            "inicio": item["inicio"].strftime("%H:%M"),
            "servicos": item["servicos"],
            "whatsapp_link": _link_cancelamento(item),
        })
    return avisos
