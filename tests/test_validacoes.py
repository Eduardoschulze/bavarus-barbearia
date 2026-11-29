"""Testes das validações e regras de negócio (não precisam de banco).

Rodar com:  python -m pytest
"""

from datetime import date, datetime

import pytest

from services.erros import ErroNegocio
from services.validacoes import (
    validar_data_agendamento,
    validar_ids_servicos,
    validar_inicio_futuro,
    validar_nome,
    validar_telefone,
    validar_transicao_status,
)

HOJE = date(2026, 12, 1)
AGORA = datetime(2026, 12, 1, 10, 0)


# RN07 - nome
def test_nome_valido_remove_espacos_extras():
    assert validar_nome("  Eduardo   Schulze ") == "Eduardo Schulze"


@pytest.mark.parametrize("nome", ["", "Ed", "Edu4rdo", "a" * 101, "<script>"])
def test_nome_invalido(nome):
    with pytest.raises(ErroNegocio):
        validar_nome(nome)


# RN07 - telefone
def test_telefone_com_mascara_vira_somente_digitos():
    assert validar_telefone("(49) 99999-1234") == "49999991234"


@pytest.mark.parametrize("telefone", ["", "4999", "(00) 99999-1234", "(49) 89999-1234", "499999912345"])
def test_telefone_invalido(telefone):
    with pytest.raises(ErroNegocio):
        validar_telefone(telefone)


# RN01 e RN02 - data
def test_data_passada_e_recusada():
    with pytest.raises(ErroNegocio) as erro:
        validar_data_agendamento(date(2026, 11, 30), hoje=HOJE)
    assert erro.value.status == 422


def test_data_alem_do_limite_e_recusada():
    with pytest.raises(ErroNegocio):
        validar_data_agendamento(date(2027, 1, 1), hoje=HOJE)


def test_data_dentro_do_limite_e_aceita():
    validar_data_agendamento(date(2026, 12, 31), hoje=HOJE)


def test_horario_que_ja_passou_e_recusado():
    with pytest.raises(ErroNegocio):
        validar_inicio_futuro(datetime(2026, 12, 1, 9, 0), agora=AGORA)


# RN08 - serviços
def test_servicos_aceita_lista_ou_texto():
    assert validar_ids_servicos([1, 2]) == [1, 2]
    assert validar_ids_servicos("3,4") == [3, 4]


@pytest.mark.parametrize("ids", [[], None, ["x"], [0], [1, 1], [1, 2, 3, 4, 5]])
def test_servicos_invalidos(ids):
    with pytest.raises(ErroNegocio):
        validar_ids_servicos(ids)


# RN10 - status
def test_transicao_permitida():
    assert validar_transicao_status("AGENDADO", "confirmado", AGORA, agora=AGORA) == "CONFIRMADO"


@pytest.mark.parametrize(
    "atual,novo",
    [("CANCELADO", "AGENDADO"), ("CONCLUIDO", "CANCELADO"), ("AGENDADO", "CONCLUIDO"), ("AGENDADO", "XYZ")],
)
def test_transicao_proibida(atual, novo):
    with pytest.raises(ErroNegocio):
        validar_transicao_status(atual, novo, AGORA, agora=AGORA)


def test_nao_conclui_atendimento_futuro():
    inicio_futuro = datetime(2026, 12, 1, 15, 0)
    with pytest.raises(ErroNegocio):
        validar_transicao_status("CONFIRMADO", "CONCLUIDO", inicio_futuro, agora=AGORA)


# RN17 / RN18 - login
from services.validacoes import validar_motivo, validar_periodo_bloqueio, validar_senha, validar_usuario


def test_usuario_vira_minusculo():
    assert validar_usuario("  Joao.Silva ") == "joao.silva"


@pytest.mark.parametrize("usuario", ["", "jo", "joão", "joao silva", "a" * 31])
def test_usuario_invalido(usuario):
    with pytest.raises(ErroNegocio):
        validar_usuario(usuario)


def test_senha_valida():
    assert validar_senha("bavarus2026") == "bavarus2026"


@pytest.mark.parametrize("senha", ["", "abc123", "somenteletras", "12345678"])
def test_senha_fraca_e_recusada(senha):
    with pytest.raises(ErroNegocio):
        validar_senha(senha)


# RN21 - bloqueios
def test_bloqueio_valido():
    validar_periodo_bloqueio(datetime(2026, 12, 1, 14), datetime(2026, 12, 1, 16), agora=AGORA)


@pytest.mark.parametrize("inicio,fim", [
    (datetime(2026, 12, 1, 16), datetime(2026, 12, 1, 14)),   # fim antes do início
    (datetime(2026, 12, 1, 8), datetime(2026, 12, 1, 9)),     # já passou
    (datetime(2027, 2, 1, 9), datetime(2027, 2, 1, 10)),      # além do limite de dias
])
def test_bloqueio_invalido(inicio, fim):
    with pytest.raises(ErroNegocio):
        validar_periodo_bloqueio(inicio, fim, agora=AGORA)


def test_motivo_obrigatorio():
    with pytest.raises(ErroNegocio):
        validar_motivo("  ")
