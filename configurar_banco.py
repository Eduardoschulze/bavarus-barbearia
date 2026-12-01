"""Prepara o banco de dados com um comando só (local ou AlwaysData).

Uso (com o .env preenchido):
    python configurar_banco.py

O que faz:
  - cria o banco DB_NAME, se ainda não existir (no XAMPP; na AlwaysData o
    banco é criado pelo painel deles e aqui só é conferido);
  - banco vazio: cria as 8 tabelas (schema.sql) e os serviços (seed.sql);
  - banco de uma versão anterior: roda só as migrações que faltam;
  - no final, avisa se ainda falta criar o dono (python criar_admin.py).

Pode rodar quantas vezes quiser: o que já existe não é mexido.
"""

import os
import re
import sys

import mysql.connector

import config
from services.cancelamento_cliente import preencher_links_faltando

PASTA_SQL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database")

# (arquivo, pergunta que diz se ele já foi aplicado)
MIGRACOES = [
    ("migracao-fotos.sql", "SHOW COLUMNS FROM barbeiros LIKE 'foto'"),
    ("migracao-sessoes.sql", "SHOW TABLES LIKE 'sessoes'"),
    ("migracao-pagamento.sql", "SHOW COLUMNS FROM agendamentos LIKE 'forma_pagamento'"),
    ("migracao-login.sql", "SHOW COLUMNS FROM barbeiros LIKE 'tentativas_login'"),
    ("migracao-balcao.sql", "SHOW COLUMNS FROM agendamentos LIKE 'origem'"),
    # Banco sem nenhum barbeiro: não há o que copiar (a consulta só pula a migração)
    ("migracao-segunda.sql",
     "SELECT 1 FROM barbeiros b WHERE NOT EXISTS "
     "(SELECT 1 FROM horarios_trabalho h WHERE h.barbeiro_id = b.id AND h.dia_semana = 1) "
     "AND EXISTS (SELECT 1 FROM horarios_trabalho h WHERE h.barbeiro_id = b.id AND h.dia_semana = 2) "
     "HAVING COUNT(*) = 0"),
    ("migracao-cancelamento-cliente.sql", "SHOW COLUMNS FROM agendamentos LIKE 'token_cancelamento'"),
]


def comandos_do_arquivo(nome):
    """Lê um .sql, tira os comentários (--) e separa os comandos pelo ';'."""
    with open(os.path.join(PASTA_SQL, nome), encoding="utf-8") as arquivo:
        linhas = [linha for linha in arquivo if not linha.strip().startswith("--")]
    return [cmd.strip() for cmd in "".join(linhas).split(";") if cmd.strip()]


def rodar_arquivo(cursor, nome):
    for comando in comandos_do_arquivo(nome):
        cursor.execute(comando)
    print(f"  OK {nome}")


def existe(cursor, consulta):
    cursor.execute(consulta)
    return cursor.fetchone() is not None


def main():
    if not config.DB_USER or not config.DB_NAME:
        sys.exit("Preencha DB_USER e DB_NAME no arquivo .env antes (copie o .env.example).")
    if not re.fullmatch(r"[A-Za-z0-9_]+", config.DB_NAME):
        sys.exit("DB_NAME só pode ter letras, números e _.")

    dados = dict(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
                 password=config.DB_PASSWORD, charset="utf8mb4")
    try:
        conexao = mysql.connector.connect(**dados)
    except mysql.connector.Error as erro:
        sys.exit(f"Não consegui conectar no MySQL/MariaDB ({erro.msg}).\n"
                 "Confira se o MySQL do XAMPP está ligado e os dados do .env.")
    cursor = conexao.cursor()

    try:
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{config.DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
    except mysql.connector.Error:
        pass   # AlwaysData: o banco já existe e o usuário não pode criar outro
    cursor.execute(f"USE `{config.DB_NAME}`")
    print(f"Banco: {config.DB_NAME} em {config.DB_HOST}")

    if not existe(cursor, "SHOW TABLES LIKE 'barbeiros'"):
        print("Banco vazio: criando as tabelas e os serviços...")
        rodar_arquivo(cursor, "schema.sql")
        rodar_arquivo(cursor, "seed.sql")
    else:
        print("O banco já tem tabelas: conferindo as atualizações...")
        faltavam = 0
        for arquivo, consulta in MIGRACOES:
            if not existe(cursor, consulta):
                rodar_arquivo(cursor, arquivo)
                faltavam += 1
        if not faltavam:
            print("  OK nada para atualizar, o banco já está na versão 7")
        # RF21 - horários marcados antes da versão 7 ganham link e código
        preenchidos = preencher_links_faltando(cursor)
        if preenchidos:
            print(f"  OK link de cancelamento criado para {preenchidos} horário(s) já marcado(s)")
        cursor.execute("SELECT COUNT(*) FROM servicos")
        if cursor.fetchone()[0] == 0:
            rodar_arquivo(cursor, "seed.sql")
    conexao.commit()

    cursor.execute("SELECT COUNT(*) FROM barbeiros WHERE perfil = 'ADMIN'")
    tem_dono = cursor.fetchone()[0] > 0
    cursor.close()
    conexao.close()

    print("\nPronto!")
    if not tem_dono:
        print("Falta criar o dono (administrador). Rode: python criar_admin.py")
    print("Depois: python app.py  ->  http://127.0.0.1:5000  e  http://127.0.0.1:5000/painel")


if __name__ == "__main__":
    main()
