"""Cálculo de horários livres, expediente, bloqueios e conflitos.

A parte de cálculo (calcular_horarios_livres, esta_no_expediente) é pura,
sem banco, para poder ser testada em tests/test_agenda.py.
"""

from datetime import datetime, time, timedelta

import config
from services.validacoes import STATUS_OCUPAM_HORARIO, dia_semana_banco


def converter_hora_mysql(valor):
    """O mysql-connector devolve colunas TIME como timedelta; converte para time."""
    if isinstance(valor, timedelta):
        segundos = int(valor.total_seconds()) % 86400
        return time(segundos // 3600, (segundos % 3600) // 60, segundos % 60)
    return valor


def _sobrepoe(inicio_a, fim_a, inicio_b, fim_b):
    """Dois intervalos se sobrepõem quando um começa antes do outro terminar."""
    return inicio_a < fim_b and fim_a > inicio_b


# ----------------------------------------------------------------------
# Funções puras (sem banco)
# ----------------------------------------------------------------------

def esta_no_expediente(inicio, fim, periodos):
    """RN03 - o atendimento inteiro precisa caber em um período de trabalho.

    `periodos` é uma lista de (datetime_inicio, datetime_fim).
    """
    return any(inicio >= p_inicio and fim <= p_fim for p_inicio, p_fim in periodos)


def calcular_horarios_livres(periodos, ocupados, duracao_minutos, agora, passo=None):
    """Gera os horários em que o atendimento cabe sem conflito.

    periodos  -> expediente do barbeiro no dia: [(inicio, fim), ...]
    ocupados  -> agendamentos ativos e bloqueios: [(inicio, fim), ...]
    agora     -> horários que já passaram não são oferecidos (RN01)
    """
    passo = timedelta(minutes=passo or config.INTERVALO_GRADE_MINUTOS)
    duracao = timedelta(minutes=duracao_minutos)
    livres = []

    for p_inicio, p_fim in periodos:
        atual = p_inicio
        while atual + duracao <= p_fim:
            fim = atual + duracao
            if atual > agora and not any(
                _sobrepoe(atual, fim, o_inicio, o_fim) for o_inicio, o_fim in ocupados
            ):
                livres.append({"inicio": atual.strftime("%H:%M"), "fim": fim.strftime("%H:%M")})
            atual += passo

    return livres


def juntar_horarios_livres(listas_de_horarios):
    """RF14 - "Sem preferência": junta os horários livres de vários barbeiros.

    Um horário aparece uma vez só, mesmo que mais de um barbeiro esteja
    livre nele. Quem vai atender é decidido na hora de gravar (RN23).
    """
    unicos = {}
    for horarios in listas_de_horarios:
        for horario in horarios:
            unicos.setdefault(horario["inicio"], horario)
    return [unicos[inicio] for inicio in sorted(unicos)]


def escolher_barbeiro_sem_preferencia(candidatos):
    """RN23 - entre os barbeiros LIVRES no horário, fica o que tem menos
    atendimentos ativos no dia (divide o trabalho); empate: ordem alfabética.

    `candidatos`: [{"id", "nome", "livre": bool, "atendimentos_no_dia": int}]
    Devolve o candidato escolhido ou None se ninguém estiver livre.
    """
    livres = [c for c in candidatos if c["livre"]]
    if not livres:
        return None
    return min(livres, key=lambda c: (c["atendimentos_no_dia"], c["nome"].lower()))


# ----------------------------------------------------------------------
# Consultas ao banco
# ----------------------------------------------------------------------

def buscar_periodos_trabalho(cursor, barbeiro_id, data_agendamento):
    cursor.execute(
        """
        SELECT hora_inicio, hora_fim
        FROM horarios_trabalho
        WHERE barbeiro_id = %s AND dia_semana = %s AND ativo = 1
        ORDER BY hora_inicio
        """,
        (barbeiro_id, dia_semana_banco(data_agendamento)),
    )
    return [
        (
            datetime.combine(data_agendamento, converter_hora_mysql(linha["hora_inicio"])),
            datetime.combine(data_agendamento, converter_hora_mysql(linha["hora_fim"])),
        )
        for linha in cursor.fetchall()
    ]


def buscar_ocupacoes(cursor, barbeiro_id, inicio_janela, fim_janela, ignorar_id=None):
    """Agendamentos que ocupam o horário (RN04, RN34) e bloqueios (RN05)
    que tocam a janela. Cancelados não ocupam."""
    cursor.execute(
        f"""
        SELECT inicio, fim FROM agendamentos
        WHERE barbeiro_id = %s
          AND status IN ({",".join(["%s"] * len(STATUS_OCUPAM_HORARIO))})
          AND inicio < %s AND fim > %s
          AND id <> %s
        """,
        (barbeiro_id, *STATUS_OCUPAM_HORARIO, fim_janela, inicio_janela, ignorar_id or 0),
    )
    agendamentos = [(linha["inicio"], linha["fim"]) for linha in cursor.fetchall()]

    cursor.execute(
        """
        SELECT inicio, fim FROM bloqueios_agenda
        WHERE (barbeiro_id = %s OR barbeiro_id IS NULL)
          AND inicio < %s AND fim > %s
        """,
        (barbeiro_id, fim_janela, inicio_janela),
    )
    bloqueios = [(linha["inicio"], linha["fim"]) for linha in cursor.fetchall()]
    return agendamentos, bloqueios


def gerar_horarios_disponiveis(cursor, barbeiro_id, data_agendamento, duracao_minutos, agora):
    periodos = buscar_periodos_trabalho(cursor, barbeiro_id, data_agendamento)
    if not periodos:
        return []
    inicio_dia = datetime.combine(data_agendamento, time.min)
    agendamentos, bloqueios = buscar_ocupacoes(
        cursor, barbeiro_id, inicio_dia, inicio_dia + timedelta(days=1)
    )
    return calcular_horarios_livres(periodos, agendamentos + bloqueios, duracao_minutos, agora)


# ----------------------------------------------------------------------
# Dias de funcionamento (RN37) - para avisar "não abrimos neste dia"
# ----------------------------------------------------------------------

# Banco: segunda=1 ... domingo=7
NOMES_DIAS = {1: "segunda", 2: "terça", 3: "quarta", 4: "quinta",
              5: "sexta", 6: "sábado", 7: "domingo"}
NOS_DIAS = {1: "às segundas", 2: "às terças", 3: "às quartas", 4: "às quintas",
            5: "às sextas", 6: "aos sábados", 7: "aos domingos"}


def dias_de_atendimento(cursor, barbeiro_id=None):
    """Dias da semana (1 a 7) em que a barbearia (ou um barbeiro) atende:
    os dias do expediente dos barbeiros ativos."""
    sql = """
        SELECT DISTINCT h.dia_semana
        FROM horarios_trabalho h
        JOIN barbeiros b ON b.id = h.barbeiro_id
        WHERE h.ativo = 1 AND b.ativo = 1
    """
    parametros = []
    if barbeiro_id:
        sql += " AND b.id = %s"
        parametros.append(barbeiro_id)
    cursor.execute(sql + " ORDER BY h.dia_semana", parametros)
    return [int(linha["dia_semana"]) for linha in cursor.fetchall()]


def descrever_dias(dias):
    """[2, 3, 4, 5, 6] -> "terça a sábado"; [2, 4, 6] -> "terça, quinta e sábado"."""
    dias = sorted(set(dias))
    if not dias:
        return ""
    if len(dias) == 1:
        return NOMES_DIAS[dias[0]]
    if len(dias) >= 3 and dias == list(range(dias[0], dias[-1] + 1)):
        return f"{NOMES_DIAS[dias[0]]} a {NOMES_DIAS[dias[-1]]}"
    nomes = [NOMES_DIAS[dia] for dia in dias]
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]
