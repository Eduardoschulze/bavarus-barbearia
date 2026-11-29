"""Rotas usadas pelo cliente na página de agendamento (T01)."""

from flask import Blueprint, jsonify, request

import config
from database.conexao import abrir_cursor
from services import agenda, agendamentos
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
