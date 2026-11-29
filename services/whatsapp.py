"""RF09 / RN22 - mensagem de confirmação pelo WhatsApp, sem API.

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


def montar_link_whatsapp(telefone, mensagem):
    """Telefone gravado com DDD (10 ou 11 dígitos) -> link wa.me com +55."""
    return f"https://wa.me/55{telefone}?text={quote(mensagem)}"
