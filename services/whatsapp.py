"""RF09 / RN22 e RF20 / RN35 - mensagens pelo WhatsApp, sem API.

Quando o barbeiro confirma um agendamento, o painel abre o link
https://wa.me/55DDDNUMERO?text=MENSAGEM. O WhatsApp (o da BAVARUS,
que precisa estar aberto no celular/computador do barbeiro) abre a
conversa do cliente com a mensagem já escrita. O barbeiro só aperta
"enviar". Por isso não há API, token ou custo.
"""

from urllib.parse import quote

from flask import has_request_context, request

import config

DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
               "sexta-feira", "sábado", "domingo"]


def endereco_site():
    """Começo do link de cancelamento: ENDERECO_SITE do .env ou, se vazio,
    o endereço por onde o painel foi aberto (funciona no localhost também)."""
    if config.ENDERECO_SITE:
        return config.ENDERECO_SITE
    if has_request_context():
        return request.url_root.rstrip("/")
    return ""


def link_de_cancelamento(token):
    """RF21 / RN39 - página onde o cliente cancela sozinho."""
    return f"{endereco_site()}/cancelar/{token}" if token else None


def montar_mensagem_confirmacao(cliente, inicio, servicos, barbeiro, token=None, codigo=None):
    """Texto com nome, data, horário, serviços e barbeiro.

    Versão 7: junto vai o link para o cliente cancelar sozinho (RF21) e o
    código curto (RN40). Agendamento antigo, sem link: continua o "é só avisar".
    """
    primeiro_nome = cliente.split()[0]
    data = f"{DIAS_SEMANA[inicio.weekday()]}, {inicio.strftime('%d/%m/%Y')}"
    texto = (
        f"Olá, {primeiro_nome}! Aqui é da {config.NOME_EMPRESA}.\n"
        f"Seu horário está confirmado:\n"
        f"📅 {data}\n"
        f"⏰ {inicio.strftime('%H:%M')}\n"
        f"✂️ {servicos}\n"
        f"💈 Barbeiro: {barbeiro}\n"
    )
    if not token:
        return texto + "Se não puder vir, é só avisar por aqui. Até lá!"
    horas = config.CANCELAMENTO_ANTECEDENCIA_HORAS
    texto += (
        f"\nNão vai poder vir? Cancele por este link "
        f"(até {horas} hora{'s' if horas != 1 else ''} antes):\n"
        f"{link_de_cancelamento(token)}\n"
    )
    if codigo:
        texto += f"Seu código: {codigo}\n"
    return texto + "\nAté lá!"


def link_whatsapp_barbearia(cliente, inicio):
    """RN38 - perto do horário: o cliente abre o WhatsApp com a mensagem pronta.

    Com WHATSAPP_BARBEARIA no .env, abre direto a conversa da BAVARUS.
    Sem o número (enquanto o projeto não está em uso na barbearia), abre o
    WhatsApp com a mensagem escrita e o cliente escolhe a conversa.
    """
    primeiro_nome = cliente.split()[0]
    data = inicio.strftime("%d/%m")
    mensagem = (
        f"Olá! Aqui é {primeiro_nome}. Tenho horário {data} às {inicio.strftime('%H:%M')} "
        f"e não vou conseguir ir. Pode cancelar, por favor?"
    )
    numero = f"55{config.WHATSAPP_BARBEARIA}" if config.WHATSAPP_BARBEARIA else ""
    return f"https://wa.me/{numero}?text={quote(mensagem)}"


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
