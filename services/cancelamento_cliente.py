"""RF21 - o cliente cancela o próprio horário, sem login (RN38 a RN40).

Como o cliente acha o agendamento dele:
1. Link secreto /cancelar/<token> (RN39): vai na mensagem de confirmação do
   WhatsApp e fica salvo no celular de quem agendou (localStorage). Quem tem
   o link vê e cancela só aquele horário. O token é aleatório e longo, então
   não dá para adivinhar nem "trocar o número" na barra de endereço.
2. Telefone + código curto (RN40): para quem trocou de celular ou perdeu o
   link. O código (4 caracteres) aparece bem grande na tela de confirmação e
   também vai na mensagem do WhatsApp. Errar o código 5 vezes seguidas para
   o mesmo telefone bloqueia a busca por 15 minutos.

RN38: pelo site o cliente cancela até 2 horas antes. Depois disso a tela
mostra "fale com a barbearia" e o botão do WhatsApp da BAVARUS.

As funções sem banco (gerar_token, gerar_codigo, normalizar_codigo,
validar_token, situacao_do_cancelamento, montar_motivo) são testadas em
tests/test_cancelamento_cliente.py.
"""

import math
import re
import secrets
from datetime import timedelta

import config
from services.erros import ErroNegocio
from services.validacoes import STATUS_ATIVOS, agora_local, validar_telefone
from services.whatsapp import link_whatsapp_barbearia

# Sem 0/O, 1/I/L: o cliente não confunde na hora de digitar
LETRAS_CODIGO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
TAMANHO_CODIGO = 4
_PADRAO_TOKEN = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
MAXIMO_TOKENS_POR_CONSULTA = 20

# Motivos que o cliente pode escolher (opcional) - texto livre não entra
MOTIVOS_CLIENTE = {
    "imprevisto": "Tive um imprevisto",
    "outro_horario": "Vou marcar outro horário",
    "saude": "Não estou me sentindo bem",
    "trabalho": "Compromisso de trabalho",
    "outro": "Outro motivo",
}

NOMES_STATUS = {
    "AGENDADO": "Aguardando confirmação",
    "CONFIRMADO": "Confirmado",
    "CANCELADO": "Cancelado",
    "CONCLUIDO": "Concluído",
}

_ERRO_CODIGO = "Telefone ou código não conferem. Confira o código que apareceu quando você agendou."


# ----------------------------------------------------------------------
# Funções sem banco
# ----------------------------------------------------------------------

def gerar_token():
    """RN39 - 32 caracteres aleatórios (secrets: próprio para segurança)."""
    return secrets.token_urlsafe(24)


def gerar_codigo():
    """RN40 - código curto, fácil de ler e digitar (ex.: 4K7P)."""
    return "".join(secrets.choice(LETRAS_CODIGO) for _ in range(TAMANHO_CODIGO))


def normalizar_codigo(texto):
    """Aceita minúsculas, espaços e hífen ("4k-7p" -> "4K7P")."""
    codigo = re.sub(r"[^A-Za-z0-9]", "", str(texto or "")).upper()
    if not codigo:
        raise ErroNegocio("Digite o código que apareceu quando você agendou.")
    if len(codigo) != TAMANHO_CODIGO or any(c not in LETRAS_CODIGO for c in codigo):
        raise ErroNegocio(_ERRO_CODIGO, 404)
    return codigo


def validar_token(token):
    if not token or not _PADRAO_TOKEN.match(str(token)):
        raise ErroNegocio("Link de cancelamento inválido. Confira se copiou o link inteiro.", 404)
    return str(token)


def situacao_do_cancelamento(status, inicio, cancelado_por, agora):
    """RN38 - diz se o cliente ainda pode cancelar pelo site.

    Devolve (pode_cancelar, aviso). O aviso explica por que não pode
    e vira o texto da tela.
    """
    if status == "CANCELADO":
        if cancelado_por == "CLIENTE":
            return False, "Você cancelou este horário."
        return False, "Este horário foi cancelado pela barbearia."
    if status == "CONCLUIDO" or inicio <= agora:
        return False, "Este horário já passou."
    limite = timedelta(hours=config.CANCELAMENTO_ANTECEDENCIA_HORAS)
    if inicio - agora < limite:
        horas = config.CANCELAMENTO_ANTECEDENCIA_HORAS
        return False, (
            f"Faltam menos de {horas} hora{'s' if horas != 1 else ''} para o seu horário, "
            "então o cancelamento precisa ser feito com a barbearia."
        )
    return True, None


def montar_motivo(chave):
    """Motivo gravado no agendamento (aparece na agenda e no relatório)."""
    if chave in (None, ""):
        return "Cancelado pelo cliente"
    if chave not in MOTIVOS_CLIENTE:
        raise ErroNegocio("Motivo inválido.")
    return f"Cancelado pelo cliente: {MOTIVOS_CLIENTE[chave]}"


# ----------------------------------------------------------------------
# Consultas
# ----------------------------------------------------------------------

_SELECT = """
    SELECT a.id, a.inicio, a.fim, a.status, a.cancelado_por,
           a.token_cancelamento, a.codigo_cliente, a.cliente_id,
           c.nome AS cliente, b.nome AS barbeiro,
           COALESCE(GROUP_CONCAT(s.nome ORDER BY s.nome SEPARATOR ', '), '') AS servicos,
           COALESCE(SUM(ags.preco_centavos), 0) AS total_centavos
    FROM agendamentos a
    JOIN clientes c ON c.id = a.cliente_id
    JOIN barbeiros b ON b.id = a.barbeiro_id
    LEFT JOIN agendamento_servicos ags ON ags.agendamento_id = a.id
    LEFT JOIN servicos s ON s.id = ags.servico_id
"""
_GROUP = """
    GROUP BY a.id, a.inicio, a.fim, a.status, a.cancelado_por, a.token_cancelamento,
             a.codigo_cliente, a.cliente_id, c.nome, b.nome
"""


def _para_tela(item, agora):
    """Só o que o cliente precisa ver (sem id, telefone ou dados de outros)."""
    pode, aviso = situacao_do_cancelamento(
        item["status"], item["inicio"], item["cancelado_por"], agora
    )
    ainda_vai_acontecer = item["status"] in STATUS_ATIVOS and item["inicio"] > agora
    return {
        "token": item["token_cancelamento"],
        "codigo": item["codigo_cliente"],
        "primeiro_nome": item["cliente"].split()[0],
        "barbeiro": item["barbeiro"],
        "servicos": item["servicos"],
        "data": item["inicio"].date().isoformat(),
        "inicio": item["inicio"].strftime("%H:%M"),
        "fim": item["fim"].strftime("%H:%M"),
        "total": int(item["total_centavos"]) / 100,
        "status": item["status"],
        "status_nome": NOMES_STATUS.get(item["status"], item["status"]),
        "cancelado_por": item["cancelado_por"],
        "pode_cancelar": pode,
        "aviso": aviso,
        # Perto do horário: botão para falar com a barbearia (RN38)
        "whatsapp_barbearia": (
            link_whatsapp_barbearia(item["cliente"], item["inicio"])
            if ainda_vai_acontecer and not pode else None
        ),
    }


def buscar_por_token(cursor, token):
    """RN39 - página aberta pelo link /cancelar/<token>."""
    token = validar_token(token)
    cursor.execute(_SELECT + " WHERE a.token_cancelamento = %s" + _GROUP, (token,))
    item = cursor.fetchone()
    if not item:
        raise ErroNegocio("Agendamento não encontrado. Confira se o link está completo.", 404)
    return _para_tela(item, agora_local())


def listar_por_tokens(cursor, tokens):
    """"Meus agendamentos" no mesmo celular: o navegador manda os tokens
    que guardou (localStorage) e recebe os horários que ainda não passaram.
    Token desconhecido é ignorado (o navegador apaga da lista dele)."""
    if not isinstance(tokens, list):
        raise ErroNegocio("Lista de agendamentos inválida.")
    validos = [t for t in tokens[:MAXIMO_TOKENS_POR_CONSULTA]
               if isinstance(t, str) and _PADRAO_TOKEN.match(t)]
    if not validos:
        return []
    agora = agora_local()
    marcadores = ",".join(["%s"] * len(validos))
    cursor.execute(
        _SELECT
        + f" WHERE a.token_cancelamento IN ({marcadores}) AND a.fim > %s AND a.status <> 'CONCLUIDO'"
        + _GROUP + " ORDER BY a.inicio",
        (*validos, agora),
    )
    return [_para_tela(item, agora) for item in cursor.fetchall()]


def buscar_por_codigo(conexao, cursor, dados):
    """RN40 - outro celular: telefone + código de um dos agendamentos.

    Acertou: devolve todos os horários do cliente que ainda não passaram
    (cada um com o seu link, que o navegador passa a guardar).
    Errou: conta a tentativa; 5 erros seguidos bloqueiam por 15 minutos.
    A mensagem de erro é a mesma para telefone sem cadastro e código errado,
    para não revelar quem é cliente da barbearia.
    """
    dados = dados if isinstance(dados, dict) else {}
    telefone = validar_telefone(dados.get("telefone"))
    codigo = normalizar_codigo(dados.get("codigo"))
    agora = agora_local()

    cursor.execute(
        "SELECT id, tentativas_codigo, codigo_bloqueado_ate FROM clientes "
        "WHERE telefone = %s FOR UPDATE",
        (telefone,),
    )
    cliente = cursor.fetchone()
    if not cliente:
        raise ErroNegocio(_ERRO_CODIGO, 404)

    bloqueado_ate = cliente["codigo_bloqueado_ate"]
    if bloqueado_ate and bloqueado_ate > agora:
        minutos = max(1, math.ceil((bloqueado_ate - agora).total_seconds() / 60))
        raise ErroNegocio(
            f"Muitas tentativas com este telefone. Tente de novo em {minutos} minuto"
            f"{'s' if minutos != 1 else ''} ou fale com a barbearia.",
            429,
        )

    cursor.execute(
        "SELECT 1 FROM agendamentos WHERE cliente_id = %s AND codigo_cliente = %s LIMIT 1",
        (cliente["id"], codigo),
    )
    if not cursor.fetchone():
        tentativas = (0 if bloqueado_ate else cliente["tentativas_codigo"]) + 1
        if tentativas >= config.CODIGO_TENTATIVAS_MAXIMAS:
            cursor.execute(
                "UPDATE clientes SET tentativas_codigo = 0, codigo_bloqueado_ate = %s WHERE id = %s",
                (agora + timedelta(minutes=config.CODIGO_BLOQUEIO_MINUTOS), cliente["id"]),
            )
            conexao.commit()
            raise ErroNegocio(
                f"Código errado {config.CODIGO_TENTATIVAS_MAXIMAS} vezes. Por segurança, a busca "
                f"por este telefone ficou bloqueada por {config.CODIGO_BLOQUEIO_MINUTOS} minutos.",
                429,
            )
        cursor.execute(
            "UPDATE clientes SET tentativas_codigo = %s, codigo_bloqueado_ate = NULL WHERE id = %s",
            (tentativas, cliente["id"]),
        )
        conexao.commit()
        restam = config.CODIGO_TENTATIVAS_MAXIMAS - tentativas
        raise ErroNegocio(f"{_ERRO_CODIGO} Restam {restam} tentativa{'s' if restam != 1 else ''}.", 404)

    cursor.execute(
        "UPDATE clientes SET tentativas_codigo = 0, codigo_bloqueado_ate = NULL WHERE id = %s",
        (cliente["id"],),
    )
    cursor.execute(
        _SELECT + " WHERE a.cliente_id = %s AND a.fim > %s AND a.status <> 'CONCLUIDO'"
        + _GROUP + " ORDER BY a.inicio",
        (cliente["id"], agora),
    )
    itens = [_para_tela(item, agora) for item in cursor.fetchall()]
    conexao.commit()
    return itens


def cancelar_pelo_cliente(conexao, cursor, token, dados):
    """RF21 - cancela pelo link. O horário volta a ficar livre na hora
    (a disponibilidade não conta agendamentos cancelados - RN04)."""
    token = validar_token(token)
    dados = dados if isinstance(dados, dict) else {}
    motivo = montar_motivo(dados.get("motivo"))

    cursor.execute(
        "SELECT id, status, inicio, cancelado_por FROM agendamentos "
        "WHERE token_cancelamento = %s FOR UPDATE",
        (token,),
    )
    agendamento = cursor.fetchone()
    if not agendamento:
        raise ErroNegocio("Agendamento não encontrado. Confira se o link está completo.", 404)

    pode, aviso = situacao_do_cancelamento(
        agendamento["status"], agendamento["inicio"], agendamento["cancelado_por"], agora_local()
    )
    if not pode:
        conexao.rollback()
        raise ErroNegocio(aviso, 422)

    cursor.execute(
        "UPDATE agendamentos SET status = 'CANCELADO', motivo_cancelamento = %s, "
        "cancelado_por = 'CLIENTE', cancelado_em = %s WHERE id = %s",
        (motivo, agora_local(), agendamento["id"]),
    )
    conexao.commit()
    return buscar_por_token(cursor, token)


# ----------------------------------------------------------------------
# Criação e migração
# ----------------------------------------------------------------------

def novo_link_e_codigo(cursor):
    """Token e código para um agendamento novo (o token é único no banco)."""
    while True:
        token = gerar_token()
        cursor.execute("SELECT 1 FROM agendamentos WHERE token_cancelamento = %s", (token,))
        if not cursor.fetchone():
            return token, gerar_codigo()


def preencher_links_faltando(cursor):
    """Versão 7: horários marcados antes da atualização (ainda por vir)
    ganham link e código. Usado pelo configurar_banco.py. Não faz commit."""
    cursor.execute(
        "SELECT id FROM agendamentos WHERE token_cancelamento IS NULL "
        "AND status IN ('AGENDADO', 'CONFIRMADO') AND inicio > %s",
        (agora_local(),),
    )
    ids = [linha["id"] if isinstance(linha, dict) else linha[0] for linha in cursor.fetchall()]
    for agendamento_id in ids:
        token, codigo = novo_link_e_codigo(cursor)
        cursor.execute(
            "UPDATE agendamentos SET token_cancelamento = %s, codigo_cliente = %s WHERE id = %s",
            (token, codigo, agendamento_id),
        )
    return len(ids)
