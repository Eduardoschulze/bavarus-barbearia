"""Relatório de atendimentos do administrador (RF17, RN29, RN30).

O dono escolhe o período, a barbearia inteira ou um barbeiro, e (se quiser)
uma forma de pagamento. O relatório lista cada atendimento e, no final,
soma quantas vezes cada serviço foi feito (Corte = 56, Barba = 85...),
quanto entrou por forma de pagamento e por barbeiro.

A parte que soma os totais (`montar_totais`) não depende do banco e é
testada em tests/test_relatorios.py.
"""

from collections import OrderedDict
from datetime import datetime, time, timedelta

from services.erros import ErroNegocio
from services.periodos import DIAS_MAXIMOS_RELATORIO, ler_intervalo
from services.permissoes import exigir_admin
from services.validacoes import (
    FORMAS_PAGAMENTO,
    NOME_SEM_FORMA_PAGAMENTO,
    SEM_FORMA_PAGAMENTO,
    nome_forma_pagamento,
    validar_id_positivo,
)

# RN29 - só entram na contagem atendimentos que aconteceram (ou vão acontecer)
STATUS_CONTADOS = ("CONFIRMADO", "CONCLUIDO")

# RF19 - de onde veio o atendimento
ORIGENS = {"SITE": "Agendado pelo site", "BALCAO": "Balcão (sem agendamento)"}


def ler_filtro_pagamento(valor):
    """Filtro opcional: uma forma de pagamento, ou "NAO_INFORMADO"
    (agendamentos antigos, de antes de existir o campo)."""
    codigo = str(valor or "").strip().upper()
    if not codigo:
        return None
    if codigo != SEM_FORMA_PAGAMENTO and codigo not in FORMAS_PAGAMENTO:
        raise ErroNegocio("Forma de pagamento inválida.")
    return codigo


def montar_totais(atendimentos, servicos_catalogo):
    """RN29 - soma os atendimentos CONTADOS (confirmados e concluídos).

    `atendimentos`: lista de dicts com status, barbeiro, forma_pagamento,
    total_centavos e itens [(servico_id, nome, preco_centavos)].
    `servicos_catalogo`: lista de (id, nome) de todos os serviços, para o
    total mostrar também os serviços que ficaram em zero.
    """
    por_servico = OrderedDict(
        (servico_id, {"servico": nome, "quantidade": 0, "valor_centavos": 0})
        for servico_id, nome in servicos_catalogo
    )
    por_pagamento = OrderedDict(
        (codigo, {"forma_pagamento": codigo, "nome": nome, "quantidade": 0, "valor_centavos": 0})
        for codigo, nome in FORMAS_PAGAMENTO.items()
    )
    por_barbeiro = {}
    por_origem = OrderedDict(
        (codigo, {"origem": codigo, "nome": nome, "quantidade": 0, "valor_centavos": 0})
        for codigo, nome in ORIGENS.items()
    )
    contados = cancelados = nao_confirmados = 0
    faturamento = 0

    for item in atendimentos:
        if item["status"] == "CANCELADO":
            cancelados += 1
            continue
        if item["status"] not in STATUS_CONTADOS:
            nao_confirmados += 1
            continue

        contados += 1
        faturamento += item["total_centavos"]

        for servico_id, nome, preco in item["itens"]:
            linha = por_servico.setdefault(
                servico_id, {"servico": nome, "quantidade": 0, "valor_centavos": 0}
            )
            linha["quantidade"] += 1
            linha["valor_centavos"] += preco

        codigo = item["forma_pagamento"] or SEM_FORMA_PAGAMENTO
        linha = por_pagamento.setdefault(
            codigo,
            {"forma_pagamento": codigo, "nome": NOME_SEM_FORMA_PAGAMENTO,
             "quantidade": 0, "valor_centavos": 0},
        )
        linha["quantidade"] += 1
        linha["valor_centavos"] += item["total_centavos"]

        linha = por_barbeiro.setdefault(
            item["barbeiro"], {"barbeiro": item["barbeiro"], "quantidade": 0, "valor_centavos": 0}
        )
        linha["quantidade"] += 1
        linha["valor_centavos"] += item["total_centavos"]

        linha = por_origem[item.get("origem") or "SITE"]
        linha["quantidade"] += 1
        linha["valor_centavos"] += item["total_centavos"]

    # "Não informado" só aparece se existir
    pagamentos = [
        linha for codigo, linha in por_pagamento.items()
        if codigo in FORMAS_PAGAMENTO or linha["quantidade"]
    ]
    return {
        "atendimentos": contados,
        "faturamento_centavos": faturamento,
        "cancelados": cancelados,
        "nao_confirmados": nao_confirmados,
        "por_servico": list(por_servico.values()),
        "por_pagamento": pagamentos,
        "por_barbeiro": sorted(
            por_barbeiro.values(), key=lambda linha: (-linha["quantidade"], linha["barbeiro"])
        ),
        "por_origem": list(por_origem.values()),
    }


def _buscar_barbeiro(cursor, barbeiro_id):
    """Barbeiro inativo também entra (o dono pode querer ver o histórico)."""
    cursor.execute("SELECT id, nome FROM barbeiros WHERE id = %s", (barbeiro_id,))
    barbeiro = cursor.fetchone()
    if not barbeiro:
        raise ErroNegocio("Barbeiro não encontrado.", 404)
    return barbeiro


def gerar_relatorio(cursor, usuario, parametros):
    """RF17 - só o administrador (RN30)."""
    exigir_admin(usuario)
    de, ate = ler_intervalo(parametros, DIAS_MAXIMOS_RELATORIO)
    barbeiro = None
    if parametros.get("barbeiro_id"):
        barbeiro = _buscar_barbeiro(
            cursor, validar_id_positivo(parametros.get("barbeiro_id"), "Barbeiro")
        )
    forma = ler_filtro_pagamento(parametros.get("forma_pagamento"))

    filtros = ["a.inicio >= %s", "a.inicio < %s"]
    valores = [datetime.combine(de, time.min), datetime.combine(ate + timedelta(days=1), time.min)]
    if barbeiro:
        filtros.append("a.barbeiro_id = %s")
        valores.append(barbeiro["id"])
    if forma == SEM_FORMA_PAGAMENTO:
        filtros.append("a.forma_pagamento IS NULL")
    elif forma:
        filtros.append("a.forma_pagamento = %s")
        valores.append(forma)

    cursor.execute(
        f"""
        SELECT a.id, a.inicio, a.status, a.forma_pagamento, a.origem, a.motivo_cancelamento,
               b.nome AS barbeiro, c.nome AS cliente,
               ags.servico_id, s.nome AS servico, ags.preco_centavos
        FROM agendamentos a
        JOIN barbeiros b ON b.id = a.barbeiro_id
        JOIN clientes c ON c.id = a.cliente_id
        LEFT JOIN agendamento_servicos ags ON ags.agendamento_id = a.id
        LEFT JOIN servicos s ON s.id = ags.servico_id
        WHERE {" AND ".join(filtros)}
        ORDER BY a.inicio, b.nome, s.nome
        """,
        valores,
    )

    # Uma linha por serviço -> junta em um atendimento com a lista de serviços
    atendimentos = OrderedDict()
    for linha in cursor.fetchall():
        item = atendimentos.get(linha["id"])
        if not item:
            item = atendimentos[linha["id"]] = {
                "id": linha["id"],
                "data": linha["inicio"].date().isoformat(),
                "horario": linha["inicio"].strftime("%H:%M"),
                "status": linha["status"],
                "barbeiro": linha["barbeiro"],
                "cliente": linha["cliente"],
                "forma_pagamento": linha["forma_pagamento"],
                "forma_pagamento_nome": nome_forma_pagamento(linha["forma_pagamento"]),
                "origem": linha["origem"],
                "motivo_cancelamento": linha["motivo_cancelamento"],
                "itens": [],
                "total_centavos": 0,
            }
        if linha["servico_id"] is not None:
            preco = int(linha["preco_centavos"])
            item["itens"].append((linha["servico_id"], linha["servico"], preco))
            item["total_centavos"] += preco

    cursor.execute("SELECT id, nome FROM servicos ORDER BY ativo DESC, nome")
    catalogo = [(s["id"], s["nome"]) for s in cursor.fetchall()]

    lista = list(atendimentos.values())
    totais = montar_totais(lista, catalogo)
    for item in lista:
        item["servicos"] = ", ".join(nome for _, nome, _ in item.pop("itens"))
        item["total"] = item["total_centavos"] / 100

    return {
        "filtros": {
            "de": de.isoformat(),
            "ate": ate.isoformat(),
            "barbeiro": barbeiro["nome"] if barbeiro else None,
            "forma_pagamento": forma,
            "forma_pagamento_nome": nome_forma_pagamento(forma) if forma else None,
        },
        "itens": lista,
        "totais": totais,
    }
