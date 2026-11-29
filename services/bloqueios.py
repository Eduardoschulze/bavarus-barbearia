"""RF10 - o barbeiro "altera a própria agenda" bloqueando horários
(folga, compromisso, consulta...). O admin pode bloquear a agenda de
qualquer barbeiro ou da barbearia inteira (feriado)."""

from datetime import datetime

from services.agenda import buscar_ocupacoes
from services.erros import ErroNegocio
from services.permissoes import barbeiro_da_consulta, eh_admin, exigir_dono_do_registro
from services.validacoes import (
    STATUS_ATIVOS,
    agora_local,
    converter_data,
    converter_horario,
    validar_id_positivo,
    validar_motivo,
    validar_periodo_bloqueio,
)


def listar_bloqueios(cursor, usuario, barbeiro_id_pedido=None):
    """Bloqueios que ainda não terminaram. O barbeiro vê os dele e os da
    barbearia inteira; o admin vê todos (ou de um barbeiro, se filtrar)."""
    barbeiro_id = barbeiro_da_consulta(usuario, barbeiro_id_pedido)
    filtro = "AND (bl.barbeiro_id = %s OR bl.barbeiro_id IS NULL)" if barbeiro_id else ""
    parametros = [agora_local()] + ([barbeiro_id] if barbeiro_id else [])
    cursor.execute(
        f"""
        SELECT bl.id, bl.barbeiro_id, bl.inicio, bl.fim, bl.motivo,
               COALESCE(b.nome, 'Barbearia inteira') AS barbeiro
        FROM bloqueios_agenda bl
        LEFT JOIN barbeiros b ON b.id = bl.barbeiro_id
        WHERE bl.fim > %s {filtro}
        ORDER BY bl.inicio
        """,
        parametros,
    )
    bloqueios = cursor.fetchall()
    for item in bloqueios:
        item["pode_remover"] = eh_admin(usuario) or item["barbeiro_id"] == usuario["id"]
        item["data"] = item["inicio"].strftime("%Y-%m-%d")
        item["inicio"] = item["inicio"].strftime("%H:%M")
        item["fim"] = item["fim"].strftime("%H:%M")
    return bloqueios


def criar_bloqueio(conexao, cursor, usuario, dados):
    if not isinstance(dados, dict):
        raise ErroNegocio("Envie os dados do bloqueio em JSON.")

    # Barbeiro: sempre na própria agenda. Admin: escolhe o barbeiro,
    # ou "toda a barbearia" (barbeiro_id vazio).
    if eh_admin(usuario):
        pedido = dados.get("barbeiro_id")
        barbeiro_id = validar_id_positivo(pedido, "Barbeiro") if pedido else None
    else:
        barbeiro_id = usuario["id"]

    data_bloqueio = converter_data(dados.get("data"))
    inicio = datetime.combine(data_bloqueio, converter_horario(dados.get("inicio")))
    fim = datetime.combine(data_bloqueio, converter_horario(dados.get("fim")))
    motivo = validar_motivo(dados.get("motivo"))
    validar_periodo_bloqueio(inicio, fim)                          # RN21

    if barbeiro_id:
        cursor.execute(
            "SELECT id FROM barbeiros WHERE id = %s AND ativo = 1 FOR UPDATE", (barbeiro_id,)
        )
        if not cursor.fetchone():
            raise ErroNegocio("Barbeiro não encontrado ou inativo.", 404)
        agendamentos, _ = buscar_ocupacoes(cursor, barbeiro_id, inicio, fim)
    else:
        marcadores = ",".join(["%s"] * len(STATUS_ATIVOS))
        cursor.execute(
            f"""SELECT inicio FROM agendamentos
                WHERE status IN ({marcadores}) AND inicio < %s AND fim > %s""",
            (*STATUS_ATIVOS, fim, inicio),
        )
        agendamentos = cursor.fetchall()

    # RN21 - não bloquear por cima de cliente já agendado
    if agendamentos:
        raise ErroNegocio(
            "Já existe cliente agendado nesse período. Cancele ou remarque antes de bloquear.",
            409,
        )

    cursor.execute(
        "INSERT INTO bloqueios_agenda (barbeiro_id, inicio, fim, motivo) VALUES (%s, %s, %s, %s)",
        (barbeiro_id, inicio, fim, motivo),
    )
    bloqueio_id = cursor.lastrowid
    conexao.commit()
    return {"id": bloqueio_id, "mensagem": "Horário bloqueado."}


def remover_bloqueio(conexao, cursor, usuario, bloqueio_id):
    cursor.execute(
        "SELECT id, barbeiro_id, fim FROM bloqueios_agenda WHERE id = %s FOR UPDATE",
        (bloqueio_id,),
    )
    bloqueio = cursor.fetchone()
    if not bloqueio:
        raise ErroNegocio("Bloqueio não encontrado.", 404)
    exigir_dono_do_registro(usuario, bloqueio["barbeiro_id"])     # RN16
    if bloqueio["fim"] <= agora_local():
        raise ErroNegocio("Esse bloqueio já terminou e fica guardado no histórico.", 422)
    cursor.execute("DELETE FROM bloqueios_agenda WHERE id = %s", (bloqueio_id,))
    conexao.commit()
    return {"id": bloqueio_id, "mensagem": "Bloqueio removido."}
