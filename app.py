"""Ponto de entrada da aplicação Flask da BAVARUS Barbeiros.

Organização:
  routes/    -> rotas HTTP (o que o navegador chama)
  services/  -> regras de negócio e validações
  database/  -> conexão e scripts SQL
  frontend/  -> HTML, CSS e JavaScript
"""

import logging
import os

import mysql.connector
from flask import Flask, jsonify, redirect, send_from_directory
from werkzeug.exceptions import HTTPException

import config
from routes.painel import painel_bp
from routes.publico import publico_bp
from services.erros import ErroNegocio

PASTA_BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_FRONTEND = os.path.join(PASTA_BASE, "frontend")


def criar_app():
    app = Flask(__name__, static_folder=None)

    # Sem FLASK_SECRET_KEY as sessões do painel seriam perdidas a cada reinício.
    app.secret_key = config.FLASK_SECRET_KEY or os.urandom(32)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=config.SESSION_COOKIE_SECURE,
        # RN24 - nada maior que a foto (2 MB) + folga chega às rotas
        MAX_CONTENT_LENGTH=config.TAMANHO_MAXIMO_FOTO + 64 * 1024,
    )
    app.json.sort_keys = False
    logging.basicConfig(level=logging.INFO)

    # ---------------- Frontend ----------------
    @app.get("/")
    def pagina_agendamento():
        return send_from_directory(PASTA_FRONTEND, "index.html")

    @app.get("/cancelar/<token>")
    @app.get("/meus-agendamentos")
    def pagina_meus_agendamentos(token=None):
        """RF21 - a mesma página do site abre já em "Meus agendamentos".
        O token fica só no caminho; o JavaScript lê e busca o horário."""
        resposta = send_from_directory(PASTA_FRONTEND, "index.html", max_age=0)
        # O link não vaza para outros sites (ex.: fontes do Google) pelo Referer
        resposta.headers["Referrer-Policy"] = "no-referrer"
        resposta.headers["Cache-Control"] = "no-store"
        return resposta

    @app.get("/painel")
    def pagina_painel():
        resposta = send_from_directory(PASTA_FRONTEND, "painel.html", max_age=0)
        # RN27 - o navegador não guarda a tela do painel (nem para o botão Voltar)
        # e ela não pode ser aberta dentro de outro site (iframe).
        resposta.headers["Cache-Control"] = "no-store"
        resposta.headers["X-Frame-Options"] = "DENY"
        return resposta

    @app.get("/admin")
    def pagina_admin_antiga():
        return redirect("/painel")

    @app.get("/frontend/<path:arquivo>")
    def arquivos_frontend(arquivo):
        return send_from_directory(PASTA_FRONTEND, arquivo)

    @app.get("/fotos/barbeiros/<arquivo>")
    def foto_barbeiro(arquivo):
        """RF15 - fotos enviadas pelo administrador no painel."""
        return send_from_directory(config.PASTA_FOTOS, arquivo, max_age=86400)

    # ---------------- API ----------------
    app.register_blueprint(publico_bp)
    app.register_blueprint(painel_bp)

    # ---------------- Tratamento de erros (regra geral 8) ----------------
    @app.errorhandler(ErroNegocio)
    def erro_negocio(erro):
        return jsonify({"erro": erro.mensagem}), erro.status

    @app.errorhandler(mysql.connector.Error)
    def erro_banco(erro):
        # O detalhe técnico vai só para o log do servidor, nunca para o usuário.
        app.logger.exception("Erro de banco de dados")
        return jsonify({"erro": "Não foi possível acessar o banco de dados. Tente novamente."}), 503

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        mensagens = {
            404: "Página ou recurso não encontrado.",
            405: "Método não permitido para esta rota.",
            413: "Os dados enviados são grandes demais (foto: no máximo 2 MB).",
        }
        return jsonify({"erro": mensagens.get(erro.code, "Requisição inválida.")}), erro.code

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        app.logger.exception("Erro inesperado")
        return jsonify({"erro": "Ocorreu um erro inesperado. Tente novamente."}), 500

    return app


app = criar_app()

if __name__ == "__main__":
    app.run(debug=config.FLASK_DEBUG)
