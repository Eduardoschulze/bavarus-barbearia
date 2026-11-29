"""RF09 / RN22 e RF20 / RN35 - mensagens pelo WhatsApp, sem API.

Quando o barbeiro confirma um agendamento, o painel abre o link
https://wa.me/55DDDNUMERO?text=MENSAGEM. O WhatsApp (o da BAVARUS,
que precisa estar aberto no celular/computador do barbeiro) abre a
conversa do cliente com a mensagem já escrita. O barbeiro só aperta
"enviar". Por isso não há API, token ou custo.
"""

from urllib.parse import quote

import config

DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
               "sexta-feira", "sábado", "domingo"]


def montar_mensagem_confirmacao(cliente, inicio, servicos, barbeiro):
    """Texto com nome, data, horário, serviços e barbeiro."""
    primeiro_nome = cliente.split()[0]
    data = f"{DIAS_SEMANA[inicio.weekday()]}, {inicio.strftime('%d/%m/%Y')}"
    return (
        f"Olá, {primeiro_nome}! Aqui é da {config.NOME_EMPRESA}.\n"
        f"Seu horário está confirmado:\n"
        f"📅 {data}\n"
        f"⏰ {inicio.strftime('%H:%M')}\n"
        f"✂️ {servicos}\n"
        f"💈 Barbeiro: {barbeiro}\n"
        f"Se não puder vir, é só avisar por aqui. Até lá!"
    )


def montar_mensagem_cancelamento(cliente, inicio, servicos, barbeiro, motivo):
    """RN35 - avisa o cliente que o horário foi cancelado e por quê.

    A mensagem sai do WhatsApp da BAVARUS, então para tirar dúvidas o
    cliente só precisa responder a própria mensagem.
    """
    primeiro_nome = cliente.split()[0]
    data = f"{DIAS_SEMANA[inicio.weekday()]}, {inicio.strftime('%d/%m/%Y')}"
    motivo = motivo.strip()
    motivo = motivo[0].upper() + motivo[1:] if motivo else motivo
    return (
        f"Olá, {primeiro_nome}! Aqui é da {config.NOME_EMPRESA}.\n"
        f"Infelizmente precisamos cancelar o seu horário:\n"
        f"📅 {data}\n"
        f"⏰ {inicio.strftime('%H:%M')}\n"
        f"✂️ {servicos}\n"
        f"💈 Barbeiro: {barbeiro}\n"
        f"Motivo: {motivo}\n"
        f"Pedimos desculpas pelo transtorno. Se tiver alguma dúvida ou quiser "
        f"marcar outro horário, é só responder esta mensagem."
    )


def montar_link_whatsapp(telefone, mensagem):
    """Telefone gravado com DDD (10 ou 11 dígitos) -> link wa.me com +55.

    Cliente sem telefone (só acontece no balcão, RN33): não há link."""
    if not telefone:
        return None
    return f"https://wa.me/55{telefone}?text={quote(mensagem)}"
