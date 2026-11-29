"""Testes da mensagem de confirmação pelo WhatsApp (RF09)."""

from datetime import datetime
from urllib.parse import parse_qs, urlparse

from services.whatsapp import montar_link_whatsapp, montar_mensagem_confirmacao

INICIO = datetime(2026, 12, 2, 14, 30)  # quarta-feira


def test_mensagem_tem_nome_data_horario_servicos_e_barbeiro():
    texto = montar_mensagem_confirmacao("Carlos Souza", INICIO, "Barba, Corte", "João")
    assert "Olá, Carlos!" in texto
    assert "quarta-feira, 02/12/2026" in texto
    assert "14:30" in texto
    assert "Barba, Corte" in texto
    assert "João" in texto


def test_link_usa_ddi_55_e_texto_codificado():
    link = montar_link_whatsapp("49999991234", "Olá, Carlos! 14:30")
    url = urlparse(link)
    assert url.netloc == "wa.me"
    assert url.path == "/5549999991234"
    assert parse_qs(url.query)["text"] == ["Olá, Carlos! 14:30"]
