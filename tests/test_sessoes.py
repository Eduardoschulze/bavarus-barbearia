"""Testes da sessão do painel (RN25, RN26)."""

from datetime import datetime, timedelta

import config
from services.sessoes import hash_do_token, sessao_expirada, token_do_cabecalho

LOGIN = datetime(2026, 11, 26, 9, 0)


def test_sessao_vale_enquanto_esta_em_uso():
    agora = LOGIN + timedelta(minutes=config.SESSAO_INATIVIDADE_MINUTOS - 1)
    assert sessao_expirada(LOGIN, LOGIN, agora) is None


def test_expira_por_falta_de_uso():
    agora = LOGIN + timedelta(minutes=config.SESSAO_INATIVIDADE_MINUTOS)
    motivo = sessao_expirada(LOGIN, LOGIN, agora)
    assert motivo and "sem usar" in motivo


def test_expira_pelo_tempo_maximo_mesmo_em_uso():
    agora = LOGIN + timedelta(hours=config.SESSAO_DURACAO_MAXIMA_HORAS)
    ultimo_uso = agora - timedelta(minutes=1)
    motivo = sessao_expirada(LOGIN, ultimo_uso, agora)
    assert motivo and "limite de tempo" in motivo


def test_le_o_token_do_cabecalho():
    assert token_do_cabecalho("Bearer abc123") == "abc123"
    assert token_do_cabecalho("bearer abc123") == "abc123"


def test_recusa_cabecalho_invalido():
    for cabecalho in (None, "", "Bearer", "Bearer ", "Basic abc", "abc", "Bearer " + "x" * 300):
        assert token_do_cabecalho(cabecalho) is None


def test_banco_guarda_so_o_hash_do_token():
    token = "token-de-exemplo"
    guardado = hash_do_token(token)
    assert guardado != token
    assert len(guardado) == 64
    assert hash_do_token(token) == guardado
