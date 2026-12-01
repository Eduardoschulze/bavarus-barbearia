"""Testes do cancelamento pelo cliente (RF21, RN38 a RN40)."""

from datetime import datetime, timedelta

import pytest

import config
from services.cancelamento_cliente import (
    LETRAS_CODIGO,
    gerar_codigo,
    gerar_token,
    montar_motivo,
    normalizar_codigo,
    situacao_do_cancelamento,
    validar_token,
)
from services.erros import ErroNegocio
from services.whatsapp import link_whatsapp_barbearia, montar_mensagem_confirmacao

AGORA = datetime(2026, 12, 1, 10, 0)


# RN39 - link secreto

def test_token_e_longo_e_diferente_a_cada_vez():
    tokens = {gerar_token() for _ in range(200)}
    assert len(tokens) == 200
    for token in tokens:
        assert len(token) == 32
        assert validar_token(token) == token


def test_token_invalido_e_recusado():
    for token in (None, "", "15", "abc", "a" * 65, "token com espaço aqui 12345", "../../etc/passwd/xxxxxxxx"):
        with pytest.raises(ErroNegocio):
            validar_token(token)


# RN40 - código curto

def test_codigo_tem_4_caracteres_faceis_de_ler():
    for _ in range(200):
        codigo = gerar_codigo()
        assert len(codigo) == 4
        assert all(c in LETRAS_CODIGO for c in codigo)
    for confuso in "01OIL":
        assert confuso not in LETRAS_CODIGO


def test_codigo_aceita_minusculas_espacos_e_hifen():
    assert normalizar_codigo("4k7p") == "4K7P"
    assert normalizar_codigo(" 4K-7P ") == "4K7P"


def test_codigo_invalido_e_recusado():
    with pytest.raises(ErroNegocio):
        normalizar_codigo("")
    for codigo in ("4K7", "4K7PX", "0OIL"):
        with pytest.raises(ErroNegocio) as erro:
            normalizar_codigo(codigo)
        assert erro.value.status == 404


# RN38 - até 2 horas antes

def test_pode_cancelar_com_antecedencia():
    inicio = AGORA + timedelta(days=2)
    assert situacao_do_cancelamento("AGENDADO", inicio, None, AGORA) == (True, None)
    assert situacao_do_cancelamento("CONFIRMADO", inicio, None, AGORA) == (True, None)


def test_pode_cancelar_exatamente_no_limite():
    inicio = AGORA + timedelta(hours=config.CANCELAMENTO_ANTECEDENCIA_HORAS)
    assert situacao_do_cancelamento("CONFIRMADO", inicio, None, AGORA)[0] is True


def test_perto_do_horario_precisa_falar_com_a_barbearia():
    inicio = AGORA + timedelta(hours=config.CANCELAMENTO_ANTECEDENCIA_HORAS) - timedelta(minutes=1)
    pode, aviso = situacao_do_cancelamento("CONFIRMADO", inicio, None, AGORA)
    assert pode is False
    assert "barbearia" in aviso


def test_horario_que_ja_passou_nao_cancela():
    pode, aviso = situacao_do_cancelamento("AGENDADO", AGORA - timedelta(minutes=5), None, AGORA)
    assert pode is False and "passou" in aviso
    assert situacao_do_cancelamento("CONCLUIDO", AGORA + timedelta(days=1), None, AGORA)[0] is False


def test_ja_cancelado_diz_quem_cancelou():
    inicio = AGORA + timedelta(days=2)
    assert "Você cancelou" in situacao_do_cancelamento("CANCELADO", inicio, "CLIENTE", AGORA)[1]
    assert "barbearia" in situacao_do_cancelamento("CANCELADO", inicio, "BARBEARIA", AGORA)[1]


# Motivo opcional, só da lista

def test_motivo_e_opcional_e_vem_da_lista():
    assert montar_motivo(None) == "Cancelado pelo cliente"
    assert montar_motivo("imprevisto") == "Cancelado pelo cliente: Tive um imprevisto"
    with pytest.raises(ErroNegocio):
        montar_motivo("<script>")


# Mensagem do WhatsApp com o link e o código

def test_confirmacao_leva_link_e_codigo(monkeypatch):
    monkeypatch.setattr(config, "ENDERECO_SITE", "https://exemplo.com")
    texto = montar_mensagem_confirmacao(
        "João Silva", datetime(2026, 12, 4, 14, 0), "Corte", "Carlos", "TOKEN123", "4K7P"
    )
    assert "https://exemplo.com/cancelar/TOKEN123" in texto
    assert "Seu código: 4K7P" in texto
    assert "até 2 horas antes" in texto


def test_confirmacao_de_agendamento_antigo_sem_link():
    texto = montar_mensagem_confirmacao("João", datetime(2026, 12, 4, 14, 0), "Corte", "Carlos")
    assert "/cancelar/" not in texto
    assert "é só avisar por aqui" in texto


def test_botao_da_barbearia_com_e_sem_numero(monkeypatch):
    inicio = datetime(2026, 12, 4, 14, 0)
    # Sem número: abre o WhatsApp com a mensagem e o cliente escolhe a conversa
    monkeypatch.setattr(config, "WHATSAPP_BARBEARIA", "")
    assert link_whatsapp_barbearia("João", inicio).startswith("https://wa.me/?text=")
    monkeypatch.setattr(config, "WHATSAPP_BARBEARIA", "47999998888")
    link = link_whatsapp_barbearia("João Silva", inicio)
    assert link.startswith("https://wa.me/5547999998888?text=")
    assert "Jo%C3%A3o" in link and "Silva" not in link
