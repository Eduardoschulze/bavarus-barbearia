"""Testes das permissões por perfil (RN15, RN16, RN17, RN20)."""

import pytest

from services.erros import ErroNegocio
from services.permissoes import (
    barbeiro_da_consulta,
    exigir_admin,
    exigir_dono_do_registro,
    exigir_nao_e_o_proprio,
)

ADMIN = {"id": 1, "nome": "Dono", "perfil": "ADMIN"}
JOAO = {"id": 2, "nome": "João", "perfil": "BARBEIRO"}


def test_barbeiro_sempre_ve_a_propria_agenda_mesmo_pedindo_outra():
    assert barbeiro_da_consulta(JOAO, None) == 2
    assert barbeiro_da_consulta(JOAO, 3) == 2


def test_admin_ve_todos_ou_o_barbeiro_escolhido():
    assert barbeiro_da_consulta(ADMIN, None) is None
    assert barbeiro_da_consulta(ADMIN, 3) == 3


def test_barbeiro_nao_altera_agenda_de_outro():
    with pytest.raises(ErroNegocio) as erro:
        exigir_dono_do_registro(JOAO, 3)
    assert erro.value.status == 403


def test_barbeiro_nao_altera_bloqueio_da_barbearia_inteira():
    with pytest.raises(ErroNegocio):
        exigir_dono_do_registro(JOAO, None)


def test_barbeiro_altera_a_propria_e_admin_altera_qualquer_uma():
    exigir_dono_do_registro(JOAO, 2)
    exigir_dono_do_registro(ADMIN, 2)
    exigir_dono_do_registro(ADMIN, None)


def test_somente_admin_cadastra_barbeiros():
    exigir_admin(ADMIN)
    with pytest.raises(ErroNegocio) as erro:
        exigir_admin(JOAO)
    assert erro.value.status == 403


def test_admin_nao_inativa_a_si_mesmo():
    with pytest.raises(ErroNegocio):
        exigir_nao_e_o_proprio(ADMIN, 1)
    exigir_nao_e_o_proprio(ADMIN, 2)
