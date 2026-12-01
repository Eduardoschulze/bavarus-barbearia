"""Rotas usadas pelo cliente na página de agendamento (T01)."""

from flask import Blueprint, jsonify, request

import config
from database.conexao import abrir_cursor
from services import agenda, agendamentos, cancelamento_cliente
from services.fotos import url_da_foto

publico_bp = Blueprint("publico", __name__, url_prefix="/api")


@publico_bp.get("/health")
def health():
    """Usado para testar se a aplicação está no ar (ex.: na AlwaysData)."""
    return jsonify({"status": "ok"})


@publico_bp.get("/barbeiros")
def listar_barbeiros():
    """RF01 - lista somente barbeiros ativos, com a foto (RF15) se tiver."""
    with abrir_cursor() as (_, cursor):
        cursor.execute("SELECT id, nome, foto FROM barbeiros WHERE ativo = 1 ORDER BY nome")
        barbeiros = cursor.fetchall()
    return jsonify([
        {"id": b["id"], "nome": b["nome"], "foto_url": url_da_foto(b["foto"])}
        for b in barbeiros
    ])


@publico_bp.get("/servicos")
def listar_servicos():
    """RF02 - lista serviços ativos com preço e duração."""
    with abrir_cursor() as (_, cursor):
        cursor.execute(
            """
            SELECT id, nome, preco_centavos, duracao_minutos
            FROM servicos
            WHERE ativo = 1
            ORDER BY nome
            """
        )
        servicos = cursor.fetchall()
    for servico in servicos:
        servico["preco"] = servico["preco_centavos"] / 100
    return jsonify(servicos)


@publico_bp.get("/funcionamento")
def funcionamento():
    """RN37 - dias em que a barbearia atende (texto da tela de data)."""
    with abrir_cursor() as (_, cursor):
        dias = agenda.dias_de_atendimento(cursor)
    return jsonify({
        "dias": dias,
        "texto": agenda.descrever_dias(dias),
        "dias_maximos_antecedencia": config.DIAS_MAXIMOS_ANTECEDENCIA,
    })


@publico_bp.get("/disponibilidade")
def disponibilidade():
    """RF03 - horários livres do barbeiro (ou de qualquer um - RF14)."""
    with abrir_cursor() as (_, cursor):
        return jsonify(agendamentos.consultar_disponibilidade(cursor, request.args))


@publico_bp.post("/agendamentos")
def criar_agendamento():
    """RF04 - cria o agendamento depois de validar todas as regras."""
    dados = request.get_json(silent=True)
    with abrir_cursor() as (conexao, cursor):
        agendamento = agendamentos.criar_agendamento(conexao, cursor, dados)
    return jsonify({"mensagem": "Agendamento realizado com sucesso.", "agendamento": agendamento}), 201


# ---------------- Meus agendamentos / cancelamento pelo cliente (RF21) ----------------

@publico_bp.post("/meus-agendamentos")
def meus_agendamentos():
    """Mesmo celular: o navegador manda os links que guardou (localStorage)."""
    dados = request.get_json(silent=True) or {}
    with abrir_cursor() as (_, cursor):
        itens = cancelamento_cliente.listar_por_tokens(cursor, dados.get("tokens"))
    return jsonify({"agendamentos": itens})


@publico_bp.post("/meus-agendamentos/codigo")
def meus_agendamentos_por_codigo():
    """Outro celular: telefone + código curto (RN40 - limite de tentativas)."""
    with abrir_cursor() as (conexao, cursor):
        itens = cancelamento_cliente.buscar_por_codigo(
            conexao, cursor, request.get_json(silent=True)
        )
    return jsonify({"agendamentos": itens})


@publico_bp.get("/cancelamento/<token>")
def ver_cancelamento(token):
    """Página aberta pelo link da mensagem do WhatsApp (RN39)."""
    with abrir_cursor() as (_, cursor):
        return jsonify(cancelamento_cliente.buscar_por_token(cursor, token))


@publico_bp.post("/cancelamento/<token>")
def cancelar(token):
    """RF21 - o cliente cancela. Até 2 horas antes (RN38)."""
    with abrir_cursor() as (conexao, cursor):
        item = cancelamento_cliente.cancelar_pelo_cliente(
            conexao, cursor, token, request.get_json(silent=True)
        )
    return jsonify({"mensagem": "Agendamento cancelado. O horário já está livre para outra pessoa.",
                    "agendamento": item})


@publico_bp.after_request
def nao_guardar_cancelamento_em_cache(resposta):
    """Os dados do agendamento não ficam no cache do navegador nem de proxies."""
    if request.path.startswith(("/api/cancelamento", "/api/meus-agendamentos")):
        resposta.headers["Cache-Control"] = "no-store"
    return resposta
