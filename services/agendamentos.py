"""Regras de negócio de agendamento (cliente, barbeiro e administrador)."""

from datetime import datetime, time, timedelta

from services.agenda import (
    buscar_ocupacoes,
    buscar_periodos_trabalho,
    escolher_barbeiro_sem_preferencia,
    esta_no_expediente,
    gerar_horarios_disponiveis,
    juntar_horarios_livres,
)
from services.erros import ErroNegocio
from services.permissoes import exigir_dono_do_registro
from services.validacoes import (
    SEM_PREFERENCIA,
    STATUS_ATIVOS,
    agora_local,
    converter_data,
    converter_horario,
    nome_forma_pagamento,
    validar_barbeiro_escolhido,
    validar_data_agendamento,
    validar_forma_pagamento,
    validar_ids_servicos,
    validar_inicio_futuro,
    validar_nome,
    validar_telefone,
    validar_transicao_status,
)
from services.whatsapp import montar_link_whatsapp, montar_mensagem_confirmacao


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

    if barbeiro_id == SEM_PREFERENCIA:
        # RF14 - horários em que pelo menos um barbeiro está livre
        horarios = juntar_horarios_livres(
            gerar_horarios_disponiveis(
                cursor, barbeiro["id"], data_agendamento, duracao_total, agora
            )
            for barbeiro in listar_ids_barbeiros_ativos(cursor)
        )
    else:
        buscar_barbeiro_ativo(cursor, barbeiro_id)
        horarios = gerar_horarios_disponiveis(
            cursor, barbeiro_id, data_agendamento, duracao_total, agora
        )
    return {
        "barbeiro_id": barbeiro_id,
        "data": data_agendamento.isoformat(),
        "duracao_total_minutos": duracao_total,
        "horarios": horarios,
    }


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

    cursor.execute(
        """
        INSERT INTO agendamentos
            (cliente_id, barbeiro_id, inicio, fim, status, forma_pagamento)
        VALUES (%s, %s, %s, %s, 'AGENDADO', %s)
        """,
        (cliente_id, barbeiro_id, inicio, fim, forma_pagamento),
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
                 c.nome, c.telefone, b.nome
        ORDER BY a.inicio, b.nome
        """,
        parametros,
    )
    agendamentos = cursor.fetchall()
    for item in agendamentos:
        # Link para reenviar a confirmação (só faz sentido se já foi confirmado)
        item["whatsapp_link"] = (
            _link_confirmacao(item) if item["status"] == "CONFIRMADO" else None
        )
        item["data"] = item["inicio"].date().isoformat()
        item["inicio"] = item["inicio"].strftime("%H:%M")
        item["fim"] = item["fim"].strftime("%H:%M")
        item["total_centavos"] = int(item["total_centavos"])
        item["total"] = item["total_centavos"] / 100
        item["forma_pagamento_nome"] = nome_forma_pagamento(item["forma_pagamento"])
    return {"de": de.isoformat(), "ate": ate.isoformat(), "agendamentos": agendamentos}


def _link_confirmacao(item):
    mensagem = montar_mensagem_confirmacao(
        item["cliente"], item["inicio"], item["servicos"], item["barbeiro"]
    )
    return montar_link_whatsapp(item["telefone"], mensagem)


def atualizar_status(conexao, cursor, usuario, agendamento_id, novo_status):
    """RF08 - muda o status (RN10) de um agendamento da agenda permitida (RN16).

    Ao CONFIRMAR, devolve o link do WhatsApp com a mensagem pronta (RF09, RN22).
    """
    cursor.execute(
        """
        SELECT a.id, a.status, a.inicio, a.barbeiro_id,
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

    novo_status = validar_transicao_status(
        agendamento["status"], novo_status, agendamento["inicio"]
    )
    cursor.execute(
        "UPDATE agendamentos SET status = %s WHERE id = %s", (novo_status, agendamento_id)
    )

    resposta = {"id": agendamento_id, "status": novo_status, "whatsapp_link": None}
    if novo_status == "CONFIRMADO":
        cursor.execute(
            """
            SELECT GROUP_CONCAT(s.nome ORDER BY s.nome SEPARATOR ', ') AS servicos
            FROM agendamento_servicos ags
            JOIN servicos s ON s.id = ags.servico_id
            WHERE ags.agendamento_id = %s
            """,
            (agendamento_id,),
        )
        agendamento["servicos"] = cursor.fetchone()["servicos"] or ""
        resposta["whatsapp_link"] = _link_confirmacao(agendamento)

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
