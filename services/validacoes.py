"""Validações de dados e regras de negócio que não dependem do banco.

Cada função cita a regra (RNxx) que implementa. A lista completa está em
docs/planejamento.md. Essas funções são testadas em tests/test_validacoes.py.
"""

import re
from datetime import date, datetime, timedelta

import config
from services.erros import ErroNegocio

STATUS_VALIDOS = {"AGENDADO", "CONFIRMADO", "CANCELADO", "CONCLUIDO"}
STATUS_ATIVOS = ("AGENDADO", "CONFIRMADO")
# RN04 / RN34 - o que ocupa o horário do barbeiro: tudo que não foi cancelado.
# CONCLUIDO entra por causa do atendimento de balcão: ele é registrado
# quando começa e ainda ocupa a cadeira até terminar.
STATUS_OCUPAM_HORARIO = ("AGENDADO", "CONFIRMADO", "CONCLUIDO")

# RN10 - transições de status permitidas.
# CANCELADO e CONCLUIDO são finais: não podem mais mudar.
TRANSICOES_PERMITIDAS = {
    "AGENDADO": {"CONFIRMADO", "CANCELADO"},
    "CONFIRMADO": {"CONCLUIDO", "CANCELADO"},
    "CANCELADO": set(),
    "CONCLUIDO": set(),
}

_PADRAO_NOME = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ' ]+$")


def agora_local():
    """Data/hora atual no fuso da barbearia, sem tzinfo (igual ao banco)."""
    return datetime.now(config.FUSO_HORARIO).replace(tzinfo=None, microsecond=0)


# ----------------------------------------------------------------------
# Cliente
# ----------------------------------------------------------------------

def validar_nome(nome):
    """RN07 - nome obrigatório, 3 a 100 letras, sem números/símbolos."""
    nome = " ".join(str(nome or "").split())
    if not nome:
        raise ErroNegocio("O nome do cliente é obrigatório.")
    if len(nome) < 3 or len(nome) > 100:
        raise ErroNegocio("O nome deve ter entre 3 e 100 caracteres.")
    if not _PADRAO_NOME.match(nome):
        raise ErroNegocio("O nome deve conter apenas letras e espaços.")
    return nome


def validar_telefone(telefone):
    """RN07 - telefone com DDD: 10 ou 11 dígitos; celular começa com 9."""
    digitos = re.sub(r"\D", "", str(telefone or ""))
    if not digitos:
        raise ErroNegocio("O telefone do cliente é obrigatório.")
    if len(digitos) not in (10, 11):
        raise ErroNegocio("Informe o telefone com DDD (10 ou 11 dígitos).")
    if digitos[0] == "0" or digitos[1] == "0":
        raise ErroNegocio("DDD inválido.")
    if len(digitos) == 11 and digitos[2] != "9":
        raise ErroNegocio("Celular com 11 dígitos deve começar com 9 após o DDD.")
    return digitos


# ----------------------------------------------------------------------
# Data, horário e serviços
# ----------------------------------------------------------------------

def converter_data(texto):
    try:
        return datetime.strptime(str(texto or ""), "%Y-%m-%d").date()
    except ValueError:
        raise ErroNegocio("Data inválida. Use o formato AAAA-MM-DD.")


def converter_horario(texto):
    try:
        return datetime.strptime(str(texto or ""), "%H:%M").time()
    except ValueError:
        raise ErroNegocio("Horário inválido. Use o formato HH:MM.")


def validar_data_agendamento(data_agendamento, hoje=None):
    """RN01 (sem datas passadas) e RN02 (máximo de dias de antecedência)."""
    hoje = hoje or agora_local().date()
    if data_agendamento < hoje:
        raise ErroNegocio("Não é possível agendar em uma data que já passou.", 422)
    limite = hoje + timedelta(days=config.DIAS_MAXIMOS_ANTECEDENCIA)
    if data_agendamento > limite:
        raise ErroNegocio(
            f"Agendamentos podem ser feitos com no máximo "
            f"{config.DIAS_MAXIMOS_ANTECEDENCIA} dias de antecedência.",
            422,
        )


def validar_inicio_futuro(inicio, agora=None):
    """RN01 - o horário de início precisa estar no futuro."""
    agora = agora or agora_local()
    if inicio <= agora:
        raise ErroNegocio("Esse horário já passou. Escolha outro horário.", 422)


def validar_ids_servicos(servico_ids):
    """RN08 - de 1 a N serviços, sem repetição, com IDs inteiros positivos."""
    if isinstance(servico_ids, str):
        servico_ids = [parte for parte in servico_ids.split(",") if parte.strip()]
    if not isinstance(servico_ids, list) or not servico_ids:
        raise ErroNegocio("Selecione pelo menos um serviço.")
    try:
        ids = [int(item) for item in servico_ids]
    except (TypeError, ValueError):
        raise ErroNegocio("Um ou mais serviços são inválidos.")
    if any(item <= 0 for item in ids):
        raise ErroNegocio("Um ou mais serviços são inválidos.")
    if len(set(ids)) != len(ids):
        raise ErroNegocio("O mesmo serviço foi selecionado mais de uma vez.")
    if len(ids) > config.MAXIMO_SERVICOS_POR_AGENDAMENTO:
        raise ErroNegocio(
            f"Selecione no máximo {config.MAXIMO_SERVICOS_POR_AGENDAMENTO} serviços "
            f"por agendamento.",
            422,
        )
    return ids


def validar_id_positivo(valor, nome_campo):
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        raise ErroNegocio(f"{nome_campo} inválido.")
    if numero <= 0:
        raise ErroNegocio(f"{nome_campo} inválido.")
    return numero


# ----------------------------------------------------------------------
# Forma de pagamento (RF18, RN31)
# ----------------------------------------------------------------------

# Código gravado no banco -> nome mostrado na tela.
# O pagamento continua sendo feito na barbearia; o cliente só informa como vai pagar.
FORMAS_PAGAMENTO = {
    "PIX": "Pix",
    "DINHEIRO": "Dinheiro",
    "DEBITO": "Cartão de débito",
    "CREDITO": "Cartão de crédito",
}
# Agendamentos feitos antes da versão 5 não têm forma de pagamento (NULL)
SEM_FORMA_PAGAMENTO = "NAO_INFORMADO"
NOME_SEM_FORMA_PAGAMENTO = "Não informado"


def validar_forma_pagamento(valor):
    """RN31 - forma de pagamento obrigatória e uma das formas aceitas."""
    codigo = str(valor or "").strip().upper()
    if not codigo:
        raise ErroNegocio("Escolha a forma de pagamento.")
    if codigo not in FORMAS_PAGAMENTO:
        raise ErroNegocio("Forma de pagamento inválida.")
    return codigo


def nome_forma_pagamento(codigo):
    return FORMAS_PAGAMENTO.get(codigo or "", NOME_SEM_FORMA_PAGAMENTO)


# Valor que o cliente envia quando escolhe "Sem preferência" (RF14)
SEM_PREFERENCIA = "qualquer"


def validar_barbeiro_escolhido(valor):
    """RF14 - o cliente escolhe um barbeiro (id) ou "Sem preferência".

    Devolve o id (int) ou a constante SEM_PREFERENCIA.
    """
    if isinstance(valor, str) and valor.strip().lower() == SEM_PREFERENCIA:
        return SEM_PREFERENCIA
    return validar_id_positivo(valor, "Barbeiro")


# ----------------------------------------------------------------------
# Status
# ----------------------------------------------------------------------

def validar_transicao_status(status_atual, novo_status, inicio, agora=None):
    """RN10 - mudanças de status permitidas.

    Também impede marcar como CONCLUIDO um atendimento que ainda não começou.
    """
    novo_status = str(novo_status or "").upper()
    if novo_status not in STATUS_VALIDOS:
        raise ErroNegocio("Status de agendamento inválido.")
    if novo_status == status_atual:
        raise ErroNegocio("O agendamento já está com esse status.", 422)
    if novo_status not in TRANSICOES_PERMITIDAS[status_atual]:
        raise ErroNegocio(
            f"Não é permitido mudar de {status_atual} para {novo_status}.", 422
        )
    agora = agora or agora_local()
    if novo_status == "CONCLUIDO" and inicio > agora:
        raise ErroNegocio(
            "Só é possível concluir um atendimento depois do horário de início.", 422
        )
    return novo_status


def dia_semana_banco(data_agendamento: date):
    """Python: segunda=0..domingo=6. Banco: segunda=1..domingo=7."""
    return data_agendamento.weekday() + 1


# ----------------------------------------------------------------------
# Login e cadastro de barbeiros (RN17, RN18)
# ----------------------------------------------------------------------

_PADRAO_USUARIO = re.compile(r"^[a-z0-9._]{3,30}$")


def validar_usuario(usuario):
    """RN17 - usuário de login: 3 a 30 caracteres, letras minúsculas,
    números, ponto ou _. É guardado em minúsculas para não haver
    "Joao" e "joao" como usuários diferentes."""
    usuario = str(usuario or "").strip().lower()
    if not usuario:
        raise ErroNegocio("O usuário é obrigatório.")
    if not _PADRAO_USUARIO.match(usuario):
        raise ErroNegocio(
            "O usuário deve ter de 3 a 30 caracteres: letras sem acento, números, ponto ou _."
        )
    return usuario


def validar_senha(senha):
    """RN18 - senha com no mínimo 8 caracteres, com pelo menos uma letra
    e um número."""
    senha = str(senha or "")
    if len(senha) < config.TAMANHO_MINIMO_SENHA:
        raise ErroNegocio(
            f"A senha deve ter pelo menos {config.TAMANHO_MINIMO_SENHA} caracteres."
        )
    if len(senha) > 72:
        raise ErroNegocio("A senha deve ter no máximo 72 caracteres.")
    if not re.search(r"[A-Za-z]", senha) or not re.search(r"\d", senha):
        raise ErroNegocio("A senha deve ter pelo menos uma letra e um número.")
    return senha


# ----------------------------------------------------------------------
# Bloqueios de agenda (RN21)
# ----------------------------------------------------------------------

def validar_motivo(motivo, do_que="do bloqueio"):
    """Motivo de bloqueio (RN21) ou de cancelamento (RN35): 3 a 150 caracteres."""
    motivo = " ".join(str(motivo or "").split())
    if len(motivo) < 3 or len(motivo) > 150:
        raise ErroNegocio(f"Informe o motivo {do_que} (3 a 150 caracteres).")
    return motivo


# ----------------------------------------------------------------------
# Atendimento de balcão (RF19) e cancelamento (RF20)
# ----------------------------------------------------------------------

# RN36 - motivo gravado quando o dono inativa o barbeiro
MOTIVO_INATIVIDADE = "Inatividade do barbeiro"

# RN33 - até quantos dias para trás dá para lançar um atendimento esquecido
DIAS_MAXIMOS_BALCAO = 30


def validar_telefone_opcional(telefone):
    """RN33 - no balcão o telefone é opcional; se vier, segue a RN07."""
    if not re.sub(r"\D", "", str(telefone or "")):
        return None
    return validar_telefone(telefone)


def validar_inicio_balcao(inicio, agora=None):
    """RN33 - registra o que já começou (não dá para lançar no futuro)
    e no máximo DIAS_MAXIMOS_BALCAO dias para trás."""
    agora = agora or agora_local()
    if inicio > agora:
        raise ErroNegocio(
            "O atendimento de balcão é registrado depois que começa. "
            "Para um horário futuro, use o agendamento pelo site.", 422
        )
    if inicio < agora - timedelta(days=DIAS_MAXIMOS_BALCAO):
        raise ErroNegocio(
            f"Só dá para registrar atendimentos dos últimos {DIAS_MAXIMOS_BALCAO} dias.", 422
        )


def validar_periodo_bloqueio(inicio, fim, agora=None):
    """RN21 - o bloqueio precisa terminar depois de começar, não pode
    começar no passado e respeita o mesmo limite de dias da agenda (RN02)."""
    agora = agora or agora_local()
    if fim <= inicio:
        raise ErroNegocio("O horário final deve ser depois do inicial.")
    if inicio < agora:
        raise ErroNegocio("Não é possível bloquear um horário que já passou.", 422)
    limite = agora.date() + timedelta(days=config.DIAS_MAXIMOS_ANTECEDENCIA)
    if inicio.date() > limite:
        raise ErroNegocio(
            f"Bloqueios podem ser feitos com no máximo "
            f"{config.DIAS_MAXIMOS_ANTECEDENCIA} dias de antecedência.",
            422,
        )
