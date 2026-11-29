"""Cria o administrador (o dono da barbearia). Rodar UMA vez, depois do schema.sql:

    python criar_admin.py

A senha é digitada no terminal (não aparece na tela) e só o hash vai para o
banco. Assim nenhuma senha fica escrita no código, no seed.sql ou no GitHub.
Se já existir um administrador, o script não faz nada: existe um único dono.
"""

from getpass import getpass

from database.conexao import abrir_cursor
from services.erros import ErroNegocio
from services.usuarios import inserir_barbeiro
from services.validacoes import validar_nome, validar_senha, validar_usuario


def main():
    with abrir_cursor() as (conexao, cursor):
        cursor.execute("SELECT nome FROM barbeiros WHERE perfil = 'ADMIN' LIMIT 1")
        existente = cursor.fetchone()
        if existente:
            print(f"Já existe um administrador: {existente['nome']}. Nada foi alterado.")
            return

        try:
            nome = validar_nome(input("Nome do dono (aparece para os clientes): "))
            usuario = validar_usuario(input("Usuário de login: "))
            senha = validar_senha(getpass("Senha (mín. 8, com letra e número): "))
            if getpass("Repita a senha: ") != senha:
                raise ErroNegocio("As senhas não conferem.")
            inserir_barbeiro(cursor, nome, usuario, senha, perfil="ADMIN")
        except ErroNegocio as erro:
            print(f"Erro: {erro.mensagem}")
            raise SystemExit(1)

        conexao.commit()
        print(f"Administrador {nome} criado. Entre em /painel com o usuário '{usuario}'.")


if __name__ == "__main__":
    main()
