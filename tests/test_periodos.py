"""Testes dos períodos da agenda e do relatório (RN28, RN30)."""

from datetime import date

import pytest

from services.erros import ErroNegocio
from services.periodos import intervalo_do_periodo, ler_intervalo, validar_intervalo

# Domingo, 29/11/2026
HOJE = date(2026, 11, 29)


def test_hoje_e_amanha():
    assert intervalo_do_periodo("hoje", HOJE) == (HOJE, HOJE)
    assert intervalo_do_periodo("amanha", HOJE) == (date(2026, 11, 30), date(2026, 11, 30))


def test_semana_vai_de_segunda_a_domingo():
    # Domingo pertence à semana que começou na segunda anterior
    assert intervalo_do_periodo("semana", HOJE) == (date(2026, 11, 23), date(2026, 11, 29))
    # Segunda começa uma semana nova
    assert intervalo_do_periodo("semana", date(2026, 11, 30)) == (date(2026, 11, 30), date(2026, 12, 6))


def test_este_mes_e_mes_que_vem():
    assert intervalo_do_periodo("mes", HOJE) == (date(2026, 11, 1), date(2026, 11, 30))
    assert intervalo_do_periodo("proximo_mes", HOJE) == (date(2026, 12, 1), date(2026, 12, 31))


def test_mes_que_vem_na_virada_do_ano_e_fevereiro():
    assert intervalo_do_periodo("proximo_mes", date(2026, 12, 15)) == (date(2027, 1, 1), date(2027, 1, 31))
    assert intervalo_do_periodo("proximo_mes", date(2028, 1, 31)) == (date(2028, 2, 1), date(2028, 2, 29))


def test_mes_passado():
    assert intervalo_do_periodo("mes_passado", HOJE) == (date(2026, 10, 1), date(2026, 10, 31))
    assert intervalo_do_periodo("mes_passado", date(2027, 1, 10)) == (date(2026, 12, 1), date(2026, 12, 31))


def test_periodo_desconhecido():
    with pytest.raises(ErroNegocio):
        intervalo_do_periodo("ano", HOJE)


def test_data_final_antes_da_inicial():
    with pytest.raises(ErroNegocio):
        validar_intervalo(date(2026, 11, 10), date(2026, 11, 1), 62)


def test_limite_de_dias():
    validar_intervalo(date(2026, 11, 1), date(2027, 1, 1), 62)          # 62 dias: pode
    with pytest.raises(ErroNegocio):
        validar_intervalo(date(2026, 11, 1), date(2027, 1, 2), 62)      # 63 dias: não


def test_ler_intervalo_aceita_as_tres_formas():
    assert ler_intervalo({"periodo": "mes"}, 62, HOJE) == (date(2026, 11, 1), date(2026, 11, 30))
    assert ler_intervalo({"de": "2026-10-01", "ate": "2026-10-31"}, 366) == (date(2026, 10, 1), date(2026, 10, 31))
    assert ler_intervalo({"data": "2026-12-02"}, 62) == (date(2026, 12, 2), date(2026, 12, 2))


def test_ler_intervalo_sem_data_final():
    with pytest.raises(ErroNegocio):
        ler_intervalo({"de": "2026-10-01"}, 366)
