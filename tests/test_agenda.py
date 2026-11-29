"""Testes do cálculo de horários livres (RN01, RN03, RN04, RN05)."""

from datetime import datetime

from services.agenda import calcular_horarios_livres, esta_no_expediente


def h(hora, minuto=0):
    return datetime(2026, 12, 2, hora, minuto)


EXPEDIENTE = [(h(9), h(12)), (h(13, 30), h(19))]


def inicios(horarios):
    return [item["inicio"] for item in horarios]


def test_atendimento_precisa_caber_no_periodo():
    assert esta_no_expediente(h(11, 20), h(12), EXPEDIENTE)
    assert not esta_no_expediente(h(11, 30), h(12, 10), EXPEDIENTE)  # invade o almoço


def test_nao_oferece_horario_ocupado():
    ocupados = [(h(9), h(9, 40))]
    livres = inicios(calcular_horarios_livres(EXPEDIENTE, ocupados, 40, agora=h(7), passo=20))
    assert "09:00" not in livres and "09:20" not in livres
    assert "09:40" in livres


def test_ultimo_horario_termina_no_fim_do_expediente():
    livres = inicios(calcular_horarios_livres([(h(9), h(10))], [], 40, agora=h(7), passo=20))
    assert livres == ["09:00", "09:20"]


def test_nao_oferece_horario_que_ja_passou():
    livres = inicios(calcular_horarios_livres([(h(9), h(10))], [], 20, agora=h(9, 30), passo=10))
    assert livres == ["09:40"]
