"""Testes dos totais do relatório (RN29) e da forma de pagamento (RN31)."""

import pytest

from services.erros import ErroNegocio
from services.permissoes import exigir_admin
from services.relatorios import ler_filtro_pagamento, montar_totais
from services.validacoes import nome_forma_pagamento, validar_forma_pagamento

CATALOGO = [(1, "Barba"), (2, "Corte"), (3, "Sobrancelha")]
CORTE = (2, "Corte", 4000)
BARBA = (1, "Barba", 3000)


def atendimento(status, itens, barbeiro="João", forma="PIX"):
    return {
        "status": status,
        "barbeiro": barbeiro,
        "forma_pagamento": forma,
        "itens": itens,
        "total_centavos": sum(preco for _, _, preco in itens),
    }


def por_nome(lista, chave):
    return {linha[chave]: linha for linha in lista}


def test_conta_cada_servico_e_mostra_os_que_ficaram_em_zero():
    totais = montar_totais(
        [
            atendimento("CONCLUIDO", [CORTE, BARBA]),
            atendimento("CONFIRMADO", [CORTE]),
            atendimento("CONCLUIDO", [BARBA]),
        ],
        CATALOGO,
    )
    servicos = por_nome(totais["por_servico"], "servico")
    assert servicos["Corte"]["quantidade"] == 2
    assert servicos["Barba"]["quantidade"] == 2
    assert servicos["Sobrancelha"]["quantidade"] == 0
    assert servicos["Corte"]["valor_centavos"] == 8000
    assert totais["atendimentos"] == 3
    assert totais["faturamento_centavos"] == 14000


def test_cancelado_e_nao_confirmado_ficam_fora_da_soma():
    totais = montar_totais(
        [
            atendimento("CONCLUIDO", [CORTE]),
            atendimento("CANCELADO", [CORTE, BARBA]),
            atendimento("AGENDADO", [BARBA]),
        ],
        CATALOGO,
    )
    servicos = por_nome(totais["por_servico"], "servico")
    assert servicos["Corte"]["quantidade"] == 1
    assert servicos["Barba"]["quantidade"] == 0
    assert totais["cancelados"] == 1
    assert totais["nao_confirmados"] == 1
    assert totais["faturamento_centavos"] == 4000


def test_totais_por_forma_de_pagamento():
    totais = montar_totais(
        [
            atendimento("CONCLUIDO", [CORTE], forma="PIX"),
            atendimento("CONCLUIDO", [CORTE, BARBA], forma="PIX"),
            atendimento("CONCLUIDO", [BARBA], forma="DINHEIRO"),
        ],
        CATALOGO,
    )
    pagamentos = por_nome(totais["por_pagamento"], "forma_pagamento")
    assert pagamentos["PIX"]["quantidade"] == 2
    assert pagamentos["PIX"]["valor_centavos"] == 11000
    assert pagamentos["DINHEIRO"]["quantidade"] == 1
    assert pagamentos["CREDITO"]["quantidade"] == 0          # aparece mesmo em zero
    assert "NAO_INFORMADO" not in pagamentos                  # só aparece se existir


def test_agendamento_antigo_sem_forma_de_pagamento():
    totais = montar_totais([atendimento("CONCLUIDO", [CORTE], forma=None)], CATALOGO)
    pagamentos = por_nome(totais["por_pagamento"], "forma_pagamento")
    assert pagamentos["NAO_INFORMADO"]["quantidade"] == 1
    assert pagamentos["NAO_INFORMADO"]["nome"] == "Não informado"


def test_totais_por_barbeiro_ordenados_por_quantidade():
    totais = montar_totais(
        [
            atendimento("CONCLUIDO", [CORTE], barbeiro="Ana"),
            atendimento("CONCLUIDO", [CORTE], barbeiro="Bruno"),
            atendimento("CONCLUIDO", [BARBA], barbeiro="Bruno"),
        ],
        CATALOGO,
    )
    assert [linha["barbeiro"] for linha in totais["por_barbeiro"]] == ["Bruno", "Ana"]


def test_relatorio_vazio():
    totais = montar_totais([], CATALOGO)
    assert totais["atendimentos"] == 0
    assert all(linha["quantidade"] == 0 for linha in totais["por_servico"])


def test_so_admin_ve_relatorio():
    exigir_admin({"id": 1, "perfil": "ADMIN"})
    with pytest.raises(ErroNegocio) as erro:
        exigir_admin({"id": 2, "perfil": "BARBEIRO"})
    assert erro.value.status == 403


def test_filtro_de_pagamento():
    assert ler_filtro_pagamento("") is None
    assert ler_filtro_pagamento("pix") == "PIX"
    assert ler_filtro_pagamento("NAO_INFORMADO") == "NAO_INFORMADO"
    with pytest.raises(ErroNegocio):
        ler_filtro_pagamento("cheque")


def test_forma_de_pagamento_obrigatoria_e_valida():
    assert validar_forma_pagamento("credito") == "CREDITO"
    with pytest.raises(ErroNegocio):
        validar_forma_pagamento("")
    with pytest.raises(ErroNegocio):
        validar_forma_pagamento("BOLETO")
    assert nome_forma_pagamento("DEBITO") == "Cartão de débito"
    assert nome_forma_pagamento(None) == "Não informado"
