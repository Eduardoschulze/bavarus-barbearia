"""Conexão com o banco MySQL/MariaDB."""

from contextlib import contextmanager

import mysql.connector

import config


def conectar_banco():
    """Abre uma conexão nova com o banco usando os dados do .env."""
    return mysql.connector.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        autocommit=False,
    )


@contextmanager
def abrir_cursor():
    """Abre conexão + cursor e garante que os dois sejam fechados.

    Uso:
        with abrir_cursor() as (conexao, cursor):
            cursor.execute(...)
            conexao.commit()

    Se acontecer qualquer erro dentro do bloco, é feito rollback para
    o banco não ficar em estado incompleto (regra geral 10 - consistência).
    """
    conexao = conectar_banco()
    cursor = conexao.cursor(dictionary=True)
    try:
        yield conexao, cursor
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()
