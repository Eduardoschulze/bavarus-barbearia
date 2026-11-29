"""Testes da foto do barbeiro (RF15, RN24)."""

import pytest

import config
from services.erros import ErroNegocio
from services.fotos import detectar_formato, remover_foto, salvar_foto, url_da_foto

BARBEIRO = {"id": 2, "nome": "João", "perfil": "BARBEIRO"}


def test_reconhece_jpg_png_e_webp_pelos_bytes():
    assert detectar_formato(b"\xff\xd8\xff\xe0" + b"0" * 20) == "jpg"
    assert detectar_formato(b"\x89PNG\r\n\x1a\n" + b"0" * 20) == "png"
    assert detectar_formato(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"


@pytest.mark.parametrize("conteudo", [b"GIF89a....", b"<script>alert(1)</script>", b"%PDF-1.7"])
def test_recusa_o_que_nao_e_imagem_aceita(conteudo):
    with pytest.raises(ErroNegocio) as erro:
        detectar_formato(conteudo)
    assert erro.value.status == 415


def test_recusa_foto_vazia_e_grande_demais():
    with pytest.raises(ErroNegocio):
        detectar_formato(b"")
    with pytest.raises(ErroNegocio) as erro:
        detectar_formato(b"\xff\xd8\xff" + b"0" * config.TAMANHO_MAXIMO_FOTO)
    assert erro.value.status == 413


def test_url_da_foto():
    assert url_da_foto("barbeiro-1-abc.jpg") == "/fotos/barbeiros/barbeiro-1-abc.jpg"
    assert url_da_foto(None) is None


def test_barbeiro_nao_troca_nem_remove_foto():
    # A permissão é conferida antes de tocar no banco: conexao/cursor nem são usados
    with pytest.raises(ErroNegocio) as erro:
        salvar_foto(None, None, BARBEIRO, 2, b"\xff\xd8\xff")
    assert erro.value.status == 403
    with pytest.raises(ErroNegocio) as erro:
        remover_foto(None, None, BARBEIRO, 2)
    assert erro.value.status == 403
