"""Fotos dos barbeiros (RF15): só o administrador envia ou remove (RN17).

A imagem chega como o próprio corpo da requisição (sem formulário) e é
conferida pelos primeiros bytes do arquivo, e não pelo nome ou pelo
Content-Type, que o navegador (ou alguém mal-intencionado) pode inventar.
"""

import os
import secrets

import config
from services.erros import ErroNegocio
from services.permissoes import exigir_admin

# Assinatura (primeiros bytes) de cada formato aceito -> extensão
_ASSINATURAS = (
    (b"\xff\xd8\xff", "jpg"),
    (b"\x89PNG\r\n\x1a\n", "png"),
)
_PREFIXO_URL = "/fotos/barbeiros/"


def detectar_formato(conteudo):
    """RN24 - aceita só JPG, PNG ou WEBP de até 2 MB. Devolve a extensão."""
    if not conteudo:
        raise ErroNegocio("Escolha uma foto para enviar.")
    if len(conteudo) > config.TAMANHO_MAXIMO_FOTO:
        raise ErroNegocio("A foto pode ter no máximo 2 MB.", 413)
    for assinatura, extensao in _ASSINATURAS:
        if conteudo.startswith(assinatura):
            return extensao
    if conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return "webp"
    raise ErroNegocio("Envie uma imagem JPG, PNG ou WEBP.", 415)


def url_da_foto(arquivo):
    """Endereço público da foto, ou None quando o barbeiro não tem foto."""
    return f"{_PREFIXO_URL}{arquivo}" if arquivo else None


def _caminho(arquivo):
    return os.path.join(config.PASTA_FOTOS, arquivo)


def _apagar_arquivo(arquivo):
    if arquivo:
        try:
            os.remove(_caminho(arquivo))
        except FileNotFoundError:
            pass


def _buscar_barbeiro(cursor, barbeiro_id):
    cursor.execute("SELECT id, foto FROM barbeiros WHERE id = %s FOR UPDATE", (barbeiro_id,))
    barbeiro = cursor.fetchone()
    if not barbeiro:
        raise ErroNegocio("Barbeiro não encontrado.", 404)
    return barbeiro


def salvar_foto(conexao, cursor, usuario_logado, barbeiro_id, conteudo):
    """Grava a foto nova com nome aleatório e só depois apaga a antiga.

    O nome do arquivo é gerado pelo servidor (nunca o nome enviado), então
    ninguém consegue gravar fora da pasta de fotos.
    """
    exigir_admin(usuario_logado)
    extensao = detectar_formato(conteudo)
    barbeiro = _buscar_barbeiro(cursor, barbeiro_id)

    os.makedirs(config.PASTA_FOTOS, exist_ok=True)
    arquivo = f"barbeiro-{barbeiro_id}-{secrets.token_hex(6)}.{extensao}"
    with open(_caminho(arquivo), "wb") as destino:
        destino.write(conteudo)

    try:
        cursor.execute("UPDATE barbeiros SET foto = %s WHERE id = %s", (arquivo, barbeiro_id))
        conexao.commit()
    except Exception:
        _apagar_arquivo(arquivo)   # banco e pasta continuam iguais (regra geral 10)
        raise

    _apagar_arquivo(barbeiro["foto"])
    return {"id": barbeiro_id, "foto_url": url_da_foto(arquivo)}


def remover_foto(conexao, cursor, usuario_logado, barbeiro_id):
    exigir_admin(usuario_logado)
    barbeiro = _buscar_barbeiro(cursor, barbeiro_id)
    if not barbeiro["foto"]:
        raise ErroNegocio("Esse barbeiro não tem foto.", 422)
    cursor.execute("UPDATE barbeiros SET foto = NULL WHERE id = %s", (barbeiro_id,))
    conexao.commit()
    _apagar_arquivo(barbeiro["foto"])
    return {"id": barbeiro_id, "foto_url": None}
