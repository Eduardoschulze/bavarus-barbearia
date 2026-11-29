"""Testes do "Sem preferência" (RF14, RN23)."""

import pytest

from services.agenda import escolher_barbeiro_sem_preferencia, juntar_horarios_livres
from services.erros import ErroNegocio
from services.validacoes import SEM_PREFERENCIA, validar_barbeiro_escolhido


def candidato(id_, nome, livre, atendimentos):
    return {"id": id_, "nome": nome, "livre": livre, "atendimentos_no_dia": atendimentos}


def test_escolhe_o_livre_com_menos_atendimentos_no_dia():
    escolhido = escolher_barbeiro_sem_preferencia([
        candidato(1, "Ana", True, 5),
        candidato(2, "Bruno", True, 2),
        candidato(3, "Caio", False, 0),   # tem menos, mas está ocupado
    ])
    assert escolhido["id"] == 2


def test_empate_vai_pela_ordem_alfabetica():
    escolhido = escolher_barbeiro_sem_preferencia([
        candidato(1, "Zeca", True, 1),
        candidato(2, "bruno", True, 1),
    ])
    assert escolhido["nome"] == "bruno"


def test_ninguem_livre_devolve_none():
    assert escolher_barbeiro_sem_preferencia([candidato(1, "Ana", False, 0)]) is None
    assert escolher_barbeiro_sem_preferencia([]) is None


def test_junta_horarios_sem_repetir_e_em_ordem():
    ana = [{"inicio": "09:00", "fim": "09:40"}, {"inicio": "10:00", "fim": "10:40"}]
    bruno = [{"inicio": "09:00", "fim": "09:40"}, {"inicio": "09:15", "fim": "09:55"}]
    assert [h["inicio"] for h in juntar_horarios_livres([ana, bruno])] == [
        "09:00", "09:15", "10:00",
    ]


def test_cliente_pode_mandar_id_ou_sem_preferencia():
    assert validar_barbeiro_escolhido("3") == 3
    assert validar_barbeiro_escolhido("qualquer") == SEM_PREFERENCIA
    assert validar_barbeiro_escolhido(" QUALQUER ") == SEM_PREFERENCIA


@pytest.mark.parametrize("valor", [None, "", "0", "-2", "abc", "todos"])
def test_barbeiro_invalido_e_recusado(valor):
    with pytest.raises(ErroNegocio):
        validar_barbeiro_escolhido(valor)
