"""Rotas do painel (T03 a T08): login, agenda, balcão, bloqueios, barbeiros e relatório.

Toda rota abaixo de /api/painel exige login (RN13). O que cada perfil
pode fazer é decidido em services/permissoes.py (RN15 e RN16).
"""

from functools import wraps

from flask import Blueprint, g, jsonify, request

import config
from database.conexao import abrir_cursor
from services import agendamentos, bloqueios, fotos, relatorios, sessoes, usuarios
from services.periodos import DIAS_MAXIMOS_AGENDA, ler_intervalo
from services.permissoes import barbeiro_da_consulta
from services.validacoes import validar_id_positivo

painel_bp = Blueprint("painel", __name__, url_prefix="/api/painel")


def login_required(funcao):
    """Só deixa passar quem tem sessão válida e continua ativo (RN13, RN19, RN25, RN26).

    O token vem no cabeçalho Authorization (a tela guarda no localStorage).
    A sessão e o barbeiro são conferidos no banco a cada requisição: se o
    dono inativar um barbeiro, ou a sessão expirar, o acesso acaba na hora.
    """

    @wraps(funcao)
    def protegida(*args, **kwargs):
        token = sessoes.token_do_cabecalho(request.headers.get("Authorization"))
        with abrir_cursor() as (conexao, cursor):
            usuario, motivo = sessoes.validar_sessao(conexao, cursor, token)
        if not usuario:
            return jsonify({"erro": motivo}), 401
        g.usuario = usuario
        g.token = token
        return funcao(*args, **kwargs)

    return protegida


@painel_bp.after_request
def nao_guardar_em_cache(resposta):
    """RN27 - nada do painel fica guardado no navegador (nem pelo botão Voltar)."""
    resposta.headers["Cache-Control"] = "no-store"
    resposta.headers["Pragma"] = "no-cache"
    return resposta


def _barbeiro_pedido():
    valor = request.args.get("barbeiro_id")
    return validar_id_positivo(valor, "Barbeiro") if valor else None


# ---------------- Login ----------------

@painel_bp.post("/login")
def login():
    """RF06 - login de barbeiro ou administrador. Abre uma sessão nova (RN25)."""
    dados = request.get_json(silent=True) or {}
    with abrir_cursor() as (conexao, cursor):
        usuario = usuarios.autenticar(conexao, cursor, dados)   # RN32 - limite de tentativas
        token = sessoes.criar_sessao(conexao, cursor, usuario["id"])
    return jsonify({
        "usuario": usuario,
        "token": token,
        "inatividade_minutos": config.SESSAO_INATIVIDADE_MINUTOS,
    })


@painel_bp.post("/logout")
def logout():
    """RN25 - apaga a sessão no servidor: o token não vale mais."""
    token = sessoes.token_do_cabecalho(request.headers.get("Authorization"))
    with abrir_cursor() as (conexao, cursor):
        sessoes.encerrar_sessao(conexao, cursor, token)
    return jsonify({"autenticado": False})


@painel_bp.get("/eu")
@login_required
def usuario_logado():
    """Quem está logado. A tela chama esta rota ao abrir (para continuar
    logado depois de atualizar a página), quando a pessoa usa o painel e no
    botão "Continuar conectado" do aviso de inatividade. Cada chamada
    renova o prazo de 15 minutos (RN26)."""
    return jsonify(g.usuario)


# ---------------- Agenda ----------------

@painel_bp.get("/agendamentos")
@login_required
def agenda():
    """RF07 / RF11 / RF16 - agenda de um dia (data=...) ou de um período
    (periodo=semana|mes|proximo_mes... ou de=...&ate=...) - RN28.
    Barbeiro vê só a própria agenda; admin vê todas (RN16)."""
    barbeiro_id = barbeiro_da_consulta(g.usuario, _barbeiro_pedido())
    de, ate = ler_intervalo(request.args, DIAS_MAXIMOS_AGENDA)
    with abrir_cursor() as (_, cursor):
        return jsonify(agendamentos.listar_agenda(cursor, de, ate, barbeiro_id))


@painel_bp.patch("/agendamentos/<int:agendamento_id>")
@login_required
def mudar_status(agendamento_id):
    """RF08 - muda o status (RN10). Ao confirmar, devolve o link do WhatsApp (RF09).
    Ao cancelar, exige o motivo e devolve o link do aviso ao cliente (RF20, RN35)."""
    dados = request.get_json(silent=True) or {}
    with abrir_cursor() as (conexao, cursor):
        resultado = agendamentos.atualizar_status(
            conexao, cursor, g.usuario, agendamento_id, dados.get("status"), dados.get("motivo")
        )
    return jsonify(resultado)


@painel_bp.patch("/agendamentos/<int:agendamento_id>/pagamento")
@login_required
def mudar_forma_pagamento(agendamento_id):
    """RF18 - corrige a forma de pagamento se o cliente pagou de outro jeito (RN31)."""
    dados = request.get_json(silent=True) or {}
    with abrir_cursor() as (conexao, cursor):
        resultado = agendamentos.atualizar_forma_pagamento(
            conexao, cursor, g.usuario, agendamento_id, dados.get("forma_pagamento")
        )
    return jsonify(resultado)


@painel_bp.post("/balcao")
@login_required
def registrar_balcao():
    """RF19 - atendimento de quem chegou sem agendar (RN33, RN34)."""
    with abrir_cursor() as (conexao, cursor):
        resultado = agendamentos.registrar_balcao(
            conexao, cursor, g.usuario, request.get_json(silent=True)
        )
    return jsonify(resultado), 201


# ---------------- Relatório (só admin) ----------------

@painel_bp.get("/relatorio")
@login_required
def relatorio():
    """RF17 - relatório por período, barbeiro e forma de pagamento (RN29, RN30)."""
    with abrir_cursor() as (_, cursor):
        return jsonify(relatorios.gerar_relatorio(cursor, g.usuario, request.args))


# ---------------- Bloqueios ----------------

@painel_bp.get("/bloqueios")
@login_required
def listar_bloqueios():
    with abrir_cursor() as (_, cursor):
        return jsonify(bloqueios.listar_bloqueios(cursor, g.usuario, _barbeiro_pedido()))


@painel_bp.post("/bloqueios")
@login_required
def criar_bloqueio():
    """RF10 - barbeiro bloqueia horário da própria agenda (RN21)."""
    with abrir_cursor() as (conexao, cursor):
        resultado = bloqueios.criar_bloqueio(
            conexao, cursor, g.usuario, request.get_json(silent=True)
        )
    return jsonify(resultado), 201


@painel_bp.delete("/bloqueios/<int:bloqueio_id>")
@login_required
def remover_bloqueio(bloqueio_id):
    with abrir_cursor() as (conexao, cursor):
        return jsonify(bloqueios.remover_bloqueio(conexao, cursor, g.usuario, bloqueio_id))


# ---------------- Barbeiros (só admin) ----------------

@painel_bp.get("/barbeiros")
@login_required
def listar_barbeiros():
    with abrir_cursor() as (_, cursor):
        return jsonify(usuarios.listar_barbeiros(cursor, g.usuario))


@painel_bp.post("/barbeiros")
@login_required
def cadastrar_barbeiro():
    """RF12 - só o administrador cadastra barbeiros (RN17)."""
    with abrir_cursor() as (conexao, cursor):
        barbeiro = usuarios.cadastrar_barbeiro(
            conexao, cursor, g.usuario, request.get_json(silent=True)
        )
    return jsonify(barbeiro), 201


@painel_bp.get("/barbeiros/<int:barbeiro_id>/horarios-futuros")
@login_required
def horarios_futuros_barbeiro(barbeiro_id):
    """RN36 - quantos horários serão cancelados se o barbeiro for inativado."""
    with abrir_cursor() as (_, cursor):
        return jsonify(usuarios.contar_horarios_futuros(cursor, g.usuario, barbeiro_id))


@painel_bp.patch("/barbeiros/<int:barbeiro_id>")
@login_required
def alterar_situacao_barbeiro(barbeiro_id):
    """RF13 - ativar/inativar barbeiro (RN12, RN20). Ao inativar, cancela os
    horários futuros dele e devolve os avisos para os clientes (RN36)."""
    with abrir_cursor() as (conexao, cursor):
        return jsonify(
            usuarios.alterar_situacao(
                conexao, cursor, g.usuario, barbeiro_id, request.get_json(silent=True)
            )
        )


@painel_bp.put("/barbeiros/<int:barbeiro_id>/foto")
@login_required
def enviar_foto_barbeiro(barbeiro_id):
    """RF15 - só o administrador troca a foto (RN17, RN24).

    A imagem vem como o corpo da requisição (Content-Type image/...).
    """
    with abrir_cursor() as (conexao, cursor):
        return jsonify(
            fotos.salvar_foto(conexao, cursor, g.usuario, barbeiro_id, request.get_data())
        )


@painel_bp.delete("/barbeiros/<int:barbeiro_id>/foto")
@login_required
def remover_foto_barbeiro(barbeiro_id):
    with abrir_cursor() as (conexao, cursor):
        return jsonify(fotos.remover_foto(conexao, cursor, g.usuario, barbeiro_id))
