"""Login (RF06, RN32) e cadastro de barbeiros pelo administrador (RF12, RF13)."""

import math
from datetime import timedelta

from werkzeug.security import check_password_hash, generate_password_hash

import config
from services.erros import ErroNegocio
from services.fotos import url_da_foto
from services.permissoes import exigir_admin, exigir_nao_e_o_proprio
from services.sessoes import encerrar_sessoes_do_barbeiro
from services.agendamentos import cancelar_futuros_do_barbeiro, contar_futuros_do_barbeiro
from services.validacoes import (
    MOTIVO_INATIVIDADE,
    agora_local,
    validar_nome,
    validar_senha,
    validar_usuario,
)

MENSAGEM_LOGIN_INVALIDO = "Usuário ou senha incorretos."


# ----------------------------------------------------------------------
# RN32 - limite de tentativas de login (funções sem banco, testadas em
# tests/test_login.py)
# ----------------------------------------------------------------------

def minutos_de_bloqueio_restantes(bloqueado_ate, agora):
    """Quantos minutos faltam para o usuário poder tentar de novo (0 = livre)."""
    if not bloqueado_ate or bloqueado_ate <= agora:
        return 0
    return math.ceil((bloqueado_ate - agora).total_seconds() / 60)


def registrar_senha_errada(tentativas, agora):
    """Soma uma senha errada. Na 5ª seguida, bloqueia por 15 minutos e
    zera o contador. Devolve (tentativas, bloqueado_ate ou None)."""
    tentativas += 1
    if tentativas >= config.LOGIN_TENTATIVAS_MAXIMAS:
        return 0, agora + timedelta(minutes=config.LOGIN_BLOQUEIO_MINUTOS)
    return tentativas, None


def mensagem_bloqueado(minutos):
    return (
        "Muitas tentativas com a senha errada. Por segurança, este usuário está "
        f"bloqueado. Tente de novo em {minutos} minuto{'s' if minutos != 1 else ''}."
    )


def autenticar(conexao, cursor, dados):
    """Confere usuário e senha (RF06) e aplica o limite de tentativas (RN32).

    A mensagem de erro é a mesma para usuário inexistente e senha errada,
    para não revelar quais usuários existem. As tentativas erradas são
    gravadas (commit) ANTES de devolver o erro: senão o rollback apagaria
    a contagem.
    """
    usuario = str(dados.get("usuario", "")).strip().lower()
    senha = str(dados.get("senha", ""))
    if not usuario or not senha:
        raise ErroNegocio("Informe usuário e senha.")

    # FOR UPDATE: duas tentativas ao mesmo tempo contam uma depois da outra
    cursor.execute(
        """
        SELECT id, nome, perfil, ativo, senha_hash, tentativas_login, bloqueado_ate
        FROM barbeiros WHERE usuario = %s FOR UPDATE
        """,
        (usuario,),
    )
    barbeiro = cursor.fetchone()
    if not barbeiro:
        raise ErroNegocio(MENSAGEM_LOGIN_INVALIDO, 401)

    agora = agora_local()
    minutos = minutos_de_bloqueio_restantes(barbeiro["bloqueado_ate"], agora)
    if minutos:
        # Bloqueado: nem confere a senha (mesmo a certa não entra)
        raise ErroNegocio(mensagem_bloqueado(minutos), 429)

    if not check_password_hash(barbeiro["senha_hash"], senha):
        tentativas, bloqueado_ate = registrar_senha_errada(barbeiro["tentativas_login"], agora)
        cursor.execute(
            "UPDATE barbeiros SET tentativas_login = %s, bloqueado_ate = %s WHERE id = %s",
            (tentativas, bloqueado_ate, barbeiro["id"]),
        )
        conexao.commit()
        if bloqueado_ate:
            raise ErroNegocio(
                f"Senha errada {config.LOGIN_TENTATIVAS_MAXIMAS} vezes seguidas. Por segurança, "
                f"este usuário foi bloqueado por {config.LOGIN_BLOQUEIO_MINUTOS} minutos.",
                429,
            )
        raise ErroNegocio(MENSAGEM_LOGIN_INVALIDO, 401)

    if not barbeiro["ativo"]:
        raise ErroNegocio("Usuário inativo. Fale com o administrador.", 403)  # RN19

    # Acertou: zera a contagem
    if barbeiro["tentativas_login"] or barbeiro["bloqueado_ate"]:
        cursor.execute(
            "UPDATE barbeiros SET tentativas_login = 0, bloqueado_ate = NULL WHERE id = %s",
            (barbeiro["id"],),
        )
    return {"id": barbeiro["id"], "nome": barbeiro["nome"], "perfil": barbeiro["perfil"]}


def listar_barbeiros(cursor, usuario):
    exigir_admin(usuario)
    cursor.execute(
        """
        SELECT id, nome, usuario, perfil, ativo, foto
        FROM barbeiros
        ORDER BY ativo DESC, nome
        """
    )
    barbeiros = cursor.fetchall()
    for item in barbeiros:
        item["ativo"] = bool(item["ativo"])
        item["foto_url"] = url_da_foto(item.pop("foto"))
    return barbeiros


def inserir_barbeiro(cursor, nome, usuario, senha, perfil="BARBEIRO"):
    """Grava o barbeiro (senha só como hash - RN18) e o expediente padrão.
    Não faz commit: quem chama decide (cadastro pelo painel ou criar_admin.py)."""
    cursor.execute("SELECT id FROM barbeiros WHERE usuario = %s", (usuario,))
    if cursor.fetchone():
        raise ErroNegocio("Já existe um barbeiro com esse usuário.", 409)   # RN17
    cursor.execute("SELECT id FROM barbeiros WHERE nome = %s", (nome,))
    if cursor.fetchone():
        raise ErroNegocio("Já existe um barbeiro com esse nome.", 409)

    cursor.execute(
        """
        INSERT INTO barbeiros (nome, usuario, senha_hash, perfil)
        VALUES (%s, %s, %s, %s)
        """,
        (nome, usuario, generate_password_hash(senha), perfil),
    )
    barbeiro_id = cursor.lastrowid
    for dia, inicio, fim in config.EXPEDIENTE_PADRAO:
        cursor.execute(
            """
            INSERT INTO horarios_trabalho (barbeiro_id, dia_semana, hora_inicio, hora_fim)
            VALUES (%s, %s, %s, %s)
            """,
            (barbeiro_id, dia, inicio, fim),
        )
    return barbeiro_id


def cadastrar_barbeiro(conexao, cursor, usuario_logado, dados):
    """RF12 - só o ADMIN cadastra. O novo usuário sempre entra como BARBEIRO:
    existe um único administrador (o dono)."""
    exigir_admin(usuario_logado)
    if not isinstance(dados, dict):
        raise ErroNegocio("Envie os dados do barbeiro em JSON.")
    nome = validar_nome(dados.get("nome"))
    usuario = validar_usuario(dados.get("usuario"))
    senha = validar_senha(dados.get("senha"))

    barbeiro_id = inserir_barbeiro(cursor, nome, usuario, senha)
    conexao.commit()
    return {"id": barbeiro_id, "nome": nome, "usuario": usuario,
            "perfil": "BARBEIRO", "ativo": True, "foto_url": None}


def contar_horarios_futuros(cursor, usuario_logado, barbeiro_id):
    """RN36 - para o aviso antes de inativar ("X horários serão cancelados")."""
    exigir_admin(usuario_logado)
    return {"id": barbeiro_id, "horarios_futuros": contar_futuros_do_barbeiro(cursor, barbeiro_id)}


def alterar_situacao(conexao, cursor, usuario_logado, barbeiro_id, dados):
    """RF13 - ativar ou inativar (RN12: nunca excluir, só inativar).

    RN36 - ao inativar, os horários futuros dele (agendados e confirmados)
    são cancelados na mesma transação, com o motivo "Inatividade do
    barbeiro", e a resposta traz o link do WhatsApp para avisar cada cliente.
    """
    exigir_admin(usuario_logado)
    ativo = (dados or {}).get("ativo")
    if not isinstance(ativo, bool):
        raise ErroNegocio("Informe se o barbeiro fica ativo (true) ou inativo (false).")
    if not ativo:
        exigir_nao_e_o_proprio(usuario_logado, barbeiro_id)   # RN20

    cursor.execute("SELECT id, ativo FROM barbeiros WHERE id = %s FOR UPDATE", (barbeiro_id,))
    barbeiro = cursor.fetchone()
    if not barbeiro:
        raise ErroNegocio("Barbeiro não encontrado.", 404)
    if bool(barbeiro["ativo"]) == ativo:
        raise ErroNegocio("O barbeiro já está nessa situação.", 422)

    cursor.execute("UPDATE barbeiros SET ativo = %s WHERE id = %s", (int(ativo), barbeiro_id))
    avisos = []
    if not ativo:
        encerrar_sessoes_do_barbeiro(cursor, barbeiro_id)   # RN19 - sai na hora
        avisos = cancelar_futuros_do_barbeiro(cursor, barbeiro_id, MOTIVO_INATIVIDADE)  # RN36
    conexao.commit()
    return {"id": barbeiro_id, "ativo": ativo, "cancelados": avisos}
