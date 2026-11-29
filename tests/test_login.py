"""Testes do limite de tentativas de login (RN32)."""

from datetime import datetime, timedelta

import config
from services.usuarios import (
    mensagem_bloqueado,
    minutos_de_bloqueio_restantes,
    registrar_senha_errada,
)

AGORA = datetime(2026, 12, 1, 10, 0)


def test_quatro_erros_ainda_nao_bloqueiam():
    tentativas = 0
    for _ in range(4):
        tentativas, bloqueado_ate = registrar_senha_errada(tentativas, AGORA)
        assert bloqueado_ate is None
    assert tentativas == 4


def test_quinto_erro_bloqueia_por_15_minutos_e_zera_contagem():
    tentativas, bloqueado_ate = registrar_senha_errada(4, AGORA)
    assert config.LOGIN_TENTATIVAS_MAXIMAS == 5
    assert bloqueado_ate == AGORA + timedelta(minutes=15)
    assert tentativas == 0


def test_minutos_restantes_arredonda_para_cima():
    bloqueado_ate = AGORA + timedelta(minutes=15)
    assert minutos_de_bloqueio_restantes(bloqueado_ate, AGORA) == 15
    assert minutos_de_bloqueio_restantes(bloqueado_ate, AGORA + timedelta(minutes=14, seconds=10)) == 1


def test_bloqueio_acaba_sozinho():
    bloqueado_ate = AGORA + timedelta(minutes=15)
    assert minutos_de_bloqueio_restantes(bloqueado_ate, bloqueado_ate) == 0
    assert minutos_de_bloqueio_restantes(bloqueado_ate, AGORA + timedelta(minutes=16)) == 0
    assert minutos_de_bloqueio_restantes(None, AGORA) == 0


def test_mensagem_no_singular_e_no_plural():
    assert "1 minuto." in mensagem_bloqueado(1)
    assert "15 minutos." in mensagem_bloqueado(15)
