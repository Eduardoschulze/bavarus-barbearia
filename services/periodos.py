"""Períodos de datas usados na agenda (RF16) e no relatório (RF17).

As funções não dependem do banco e são testadas em tests/test_periodos.py.
Todas devolvem (primeiro_dia, ultimo_dia), os dois dias INCLUÍDOS.
"""

from datetime import date, timedelta

from services.erros import ErroNegocio
from services.validacoes import agora_local, converter_data

# RN28 - atalhos da agenda e do relatório
PERIODOS = {
    "hoje": "Hoje",
    "amanha": "Amanhã",
    "semana": "Esta semana",
    "mes": "Este mês",
    "proximo_mes": "Mês que vem",
    "mes_passado": "Mês passado",
}

# RN28 - a agenda mostra no máximo 62 dias de uma vez (dois meses)
DIAS_MAXIMOS_AGENDA = 62
# RN30 - o relatório cobre no máximo 1 ano por consulta
DIAS_MAXIMOS_RELATORIO = 366


def primeiro_dia_do_mes(dia: date):
    return dia.replace(day=1)


def ultimo_dia_do_mes(dia: date):
    proximo = (dia.replace(day=28) + timedelta(days=4)).replace(day=1)
    return proximo - timedelta(days=1)


def intervalo_do_periodo(nome, hoje=None):
    """RN28 - converte o atalho no intervalo de datas.

    "semana" vai de segunda a domingo da semana atual.
    "mes" e "proximo_mes" vão do dia 1 ao último dia do mês.
    """
    hoje = hoje or agora_local().date()
    nome = str(nome or "").strip().lower()
    if nome == "hoje":
        return hoje, hoje
    if nome == "amanha":
        amanha = hoje + timedelta(days=1)
        return amanha, amanha
    if nome == "semana":
        segunda = hoje - timedelta(days=hoje.weekday())
        return segunda, segunda + timedelta(days=6)
    if nome == "mes":
        return primeiro_dia_do_mes(hoje), ultimo_dia_do_mes(hoje)
    if nome == "proximo_mes":
        inicio = ultimo_dia_do_mes(hoje) + timedelta(days=1)
        return inicio, ultimo_dia_do_mes(inicio)
    if nome == "mes_passado":
        fim = primeiro_dia_do_mes(hoje) - timedelta(days=1)
        return primeiro_dia_do_mes(fim), fim
    raise ErroNegocio("Período inválido.")


def validar_intervalo(de, ate, dias_maximos):
    """RN28 / RN30 - a data final não pode ser antes da inicial e o
    intervalo tem um tamanho máximo (para a consulta não ficar pesada)."""
    if ate < de:
        raise ErroNegocio("A data final deve ser igual ou depois da data inicial.")
    if (ate - de).days + 1 > dias_maximos:
        raise ErroNegocio(f"Escolha um período de no máximo {dias_maximos} dias.", 422)
    return de, ate


def ler_intervalo(parametros, dias_maximos, hoje=None):
    """Lê o intervalo pedido pela tela, em uma destas formas:

    - periodo=semana (ou hoje, amanha, mes, proximo_mes, mes_passado)
    - de=AAAA-MM-DD&ate=AAAA-MM-DD
    - data=AAAA-MM-DD (um dia só, como era antes)
    """
    if parametros.get("periodo"):
        de, ate = intervalo_do_periodo(parametros.get("periodo"), hoje)
    elif parametros.get("de") or parametros.get("ate"):
        de = converter_data(parametros.get("de"))
        ate = converter_data(parametros.get("ate"))
    else:
        de = ate = converter_data(parametros.get("data"))
    return validar_intervalo(de, ate, dias_maximos)
