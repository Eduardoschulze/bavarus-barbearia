"""Sessões do painel (RN25 a RN27).

Como funciona:
- No login o servidor gera um token aleatório e devolve para a tela.
  No banco fica só o hash (SHA-256) do token, nunca o token.
- A tela guarda o token no navegador (localStorage) e o manda no cabeçalho
  "Authorization: Bearer <token>" em cada chamada. Desde a versão 7,
  atualizar a página ou fechar e abrir o navegador não pede a senha de
  novo enquanto a sessão valer (RN25).
- Cada chamada renova o prazo. A tela também chama /api/painel/eu quando a
  pessoa toca, digita ou rola a tela, então "usar o painel" mantém o login.
- "Sair" apaga a sessão do banco: o token deixa de valer na hora, mesmo
  que alguém tenha copiado (RN25).
- Sem uso por 15 minutos, ou 8 horas depois do login, a sessão expira
  (RN26). Quem confere é o servidor: um token guardado ou copiado não
  vale depois disso. Os limites vêm do config.py.

As funções sessao_expirada e hash_do_token não usam o banco e são
testadas em tests/test_sessoes.py.
"""

import hashlib
import secrets
from datetime import timedelta

import config
from services.validacoes import agora_local


def hash_do_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sessao_expirada(criada_em, ultimo_uso, agora):
    """RN26 - devolve o motivo da expiração, ou None se a sessão vale."""
    if agora - ultimo_uso >= timedelta(minutes=config.SESSAO_INATIVIDADE_MINUTOS):
        return "Você ficou um tempo sem usar o painel e saiu por segurança. Entre novamente."
    if agora - criada_em >= timedelta(hours=config.SESSAO_DURACAO_MAXIMA_HORAS):
        return "Sua sessão chegou ao limite de tempo. Entre novamente."
    return None


def token_do_cabecalho(cabecalho):
    """Lê o token de 'Authorization: Bearer <token>'."""
    if not cabecalho:
        return None
    tipo, _, token = cabecalho.partition(" ")
    token = token.strip()
    if tipo.lower() != "bearer" or not token or len(token) > 200:
        return None
    return token


def criar_sessao(conexao, cursor, barbeiro_id):
    """Abre uma sessão nova e devolve o token (só a tela fica com ele)."""
    agora = agora_local()
    # Faxina: sessões que já expiraram não servem para nada
    cursor.execute(
        "DELETE FROM sessoes WHERE ultimo_uso < %s OR criada_em < %s",
        (
            agora - timedelta(minutes=config.SESSAO_INATIVIDADE_MINUTOS),
            agora - timedelta(hours=config.SESSAO_DURACAO_MAXIMA_HORAS),
        ),
    )
    token = secrets.token_urlsafe(32)
    cursor.execute(
        """
        INSERT INTO sessoes (barbeiro_id, token_hash, criada_em, ultimo_uso)
        VALUES (%s, %s, %s, %s)
        """,
        (barbeiro_id, hash_do_token(token), agora, agora),
    )
    conexao.commit()
    return token


def validar_sessao(conexao, cursor, token):
    """Devolve (usuario, None) se a sessão vale, ou (None, motivo).

    O barbeiro é lido junto, a cada requisição: se o dono inativar alguém,
    ele perde o acesso na próxima ação (RN19).
    """
    if not token:
        return None, "Faça login para continuar."
    cursor.execute(
        """
        SELECT s.id AS sessao_id, s.criada_em, s.ultimo_uso,
               b.id, b.nome, b.perfil, b.ativo
        FROM sessoes s
        JOIN barbeiros b ON b.id = s.barbeiro_id
        WHERE s.token_hash = %s
        """,
        (hash_do_token(token),),
    )
    linha = cursor.fetchone()
    if not linha:
        return None, "Sessão encerrada. Entre novamente."

    agora = agora_local()
    motivo = sessao_expirada(linha["criada_em"], linha["ultimo_uso"], agora)
    if not motivo and not linha["ativo"]:
        motivo = "Usuário inativo. Fale com o administrador."
    if motivo:
        cursor.execute("DELETE FROM sessoes WHERE id = %s", (linha["sessao_id"],))
        conexao.commit()
        return None, motivo

    cursor.execute("UPDATE sessoes SET ultimo_uso = %s WHERE id = %s", (agora, linha["sessao_id"]))
    conexao.commit()
    return {"id": linha["id"], "nome": linha["nome"], "perfil": linha["perfil"]}, None


def encerrar_sessao(conexao, cursor, token):
    """RN25 - "Sair": o token deixa de valer na hora."""
    if not token:
        return
    cursor.execute("DELETE FROM sessoes WHERE token_hash = %s", (hash_do_token(token),))
    conexao.commit()


def encerrar_sessoes_do_barbeiro(cursor, barbeiro_id):
    """Ao inativar um barbeiro, todas as sessões dele são apagadas.
    Não faz commit: quem chama decide."""
    cursor.execute("DELETE FROM sessoes WHERE barbeiro_id = %s", (barbeiro_id,))
