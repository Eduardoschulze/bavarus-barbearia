"""Testes da versão 6: atendimento de balcão (RF19, RN33, RN34) e
cancelamento com motivo e aviso ao cliente (RF20, RN35, RN36)."""

from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest

from services.erros import ErroNegocio
from services.relatorios import montar_totais
from services.validacoes import (
    DIAS_MAXIMOS_BALCAO,
    MOTIVO_INATIVIDADE,
    STATUS_OCUPAM_HORARIO,
    validar_inicio_balcao,
    validar_motivo,
    validar_telefone_opcional,
)
from services.whatsapp import montar_link_whatsapp, montar_mensagem_cancelamento

AGORA = datetime(2026, 12, 1, 14, 0)
INICIO = datetime(2026, 12, 2, 9, 45)  # quarta-feira


# ---------------- RN33 - balcão ----------------

def test_balcao_aceita_horario_que_ja_comecou():
    validar_inicio_balcao(AGORA - timedelta(minutes=20), agora=AGORA)
    validar_inicio_balcao(AGORA, agora=AGORA)


def test_balcao_nao_aceita_horario_no_futuro():
    with pytest.raises(ErroNegocio) as erro:
        validar_inicio_balcao(AGORA + timedelta(minutes=5), agora=AGORA)
    assert erro.value.status == 422
    assert "agendamento pelo site" in erro.value.mensagem


def test_balcao_aceita_ate_30_dias_para_tras():
    validar_inicio_balcao(AGORA - timedelta(days=DIAS_MAXIMOS_BALCAO), agora=AGORA)
    with pytest.raises(ErroNegocio):
        validar_inicio_balcao(AGORA - timedelta(days=DIAS_MAXIMOS_BALCAO, minutes=1), agora=AGORA)


def test_telefone_opcional_no_balcao():
    assert validar_telefone_opcional("") is None
    assert validar_telefone_opcional(None) is None
    assert validar_telefone_opcional("(49) 99999-1234") == "49999991234"
    with pytest.raises(ErroNegocio):
        validar_telefone_opcional("123")   # se vier, precisa ser válido (RN07)


def test_concluido_tambem_ocupa_o_horario():
    # RN34 - o balcão entra como CONCLUIDO e ainda ocupa a cadeira até terminar
    assert "CONCLUIDO" in STATUS_OCUPAM_HORARIO
    assert "CANCELADO" not in STATUS_OCUPAM_HORARIO


# ---------------- RN35 - motivo e aviso ----------------

def test_motivo_do_cancelamento_obrigatorio():
    with pytest.raises(ErroNegocio) as erro:
        validar_motivo("  ", "do cancelamento")
    assert "motivo do cancelamento" in erro.value.mensagem
    assert validar_motivo("  Compromisso   com a minha mãe ", "do cancelamento") == \
        "Compromisso com a minha mãe"


def test_mensagem_de_cancelamento_tem_tudo_e_o_motivo():
    texto = montar_mensagem_cancelamento(
        "João da Silva", INICIO, "Barba, Corte", "Diego", "vou resolver um problema com meu filho"
    )
    assert "Olá, João!" in texto
    assert "cancelar o seu horário" in texto
    assert "quarta-feira, 02/12/2026" in texto
    assert "09:45" in texto
    assert "Barba, Corte" in texto
    assert "Diego" in texto
    assert "Motivo: Vou resolver um problema com meu filho" in texto
    assert "é só responder esta mensagem" in texto


def test_aviso_de_inatividade_do_barbeiro():
    texto = montar_mensagem_cancelamento("Ana", INICIO, "Corte", "Diego", MOTIVO_INATIVIDADE)
    assert "Motivo: Inatividade do barbeiro" in texto


def test_link_do_aviso_vai_para_o_cliente():
    texto = montar_mensagem_cancelamento("Ana", INICIO, "Corte", "Diego", "Acidente")
    url = urlparse(montar_link_whatsapp("49999991234", texto))
    assert url.path == "/5549999991234"
    assert parse_qs(url.query)["text"] == [texto]


def test_cliente_sem_telefone_nao_tem_link():
    assert montar_link_whatsapp(None, "qualquer") is None
    assert montar_link_whatsapp("", "qualquer") is None


# ---------------- Relatório separa site e balcão ----------------

def test_relatorio_separa_site_e_balcao():
    corte = (2, "Corte", 4000)
    barba = (1, "Barba", 3000)

    def item(status, itens, origem):
        return {"status": status, "barbeiro": "Diego", "forma_pagamento": "PIX",
                "itens": itens, "total_centavos": sum(p for _, _, p in itens), "origem": origem}

    totais = montar_totais(
        [
            item("CONCLUIDO", [corte, barba], "BALCAO"),
            item("CONCLUIDO", [corte], "SITE"),
            item("CONFIRMADO", [barba], "SITE"),
            item("CANCELADO", [corte], "SITE"),
        ],
        [(1, "Barba"), (2, "Corte")],
    )
    origem = {linha["origem"]: linha for linha in totais["por_origem"]}
    assert origem["BALCAO"]["quantidade"] == 1
    assert origem["BALCAO"]["valor_centavos"] == 7000
    assert origem["SITE"]["quantidade"] == 2
    assert origem["SITE"]["valor_centavos"] == 7000
    assert totais["faturamento_centavos"] == 14000
    assert totais["cancelados"] == 1


# ---------------- RN37 - dias em que a barbearia abre ----------------

from services.agenda import NOS_DIAS, descrever_dias  # noqa: E402


def test_descreve_dias_seguidos_e_salteados():
    assert descrever_dias([2, 3, 4, 5, 6]) == "terça a sábado"
    assert descrever_dias([6, 2, 3, 4, 5, 2]) == "terça a sábado"
    assert descrever_dias([2, 4, 6]) == "terça, quinta e sábado"
    assert descrever_dias([5, 6]) == "sexta e sábado"
    assert descrever_dias([6]) == "sábado"
    assert descrever_dias([]) == ""


def test_aviso_de_dia_fechado():
    assert NOS_DIAS[7] == "aos domingos"
    assert NOS_DIAS[1] == "às segundas"


def test_expediente_padrao_de_segunda_a_sabado():
    import config
    dias = sorted({dia for dia, _, _ in config.EXPEDIENTE_PADRAO})
    assert dias == [1, 2, 3, 4, 5, 6]
    assert descrever_dias(dias) == "segunda a sábado"
