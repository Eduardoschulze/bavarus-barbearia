"""Configurações da aplicação lidas das variáveis de ambiente (.env).

Nenhuma senha ou chave fica escrita no código: tudo vem do arquivo .env
(local) ou das variáveis de ambiente configuradas na AlwaysData.
"""

import os
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()


def _bool(nome, padrao="false"):
    return os.getenv(nome, padrao).strip().lower() in {"1", "true", "sim", "yes"}


# Banco de dados MySQL/MariaDB
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "")

# Segurança do painel (o login é por usuário, guardado no banco)
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "")
SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE")

# Sessão do painel (RN26): sai sozinho depois de X minutos sem uso
# (tocar, digitar ou rolar a tela conta como uso) e, de qualquer jeito,
# X horas depois do login.
SESSAO_INATIVIDADE_MINUTOS = int(os.getenv("SESSAO_INATIVIDADE_MINUTOS", "15"))
SESSAO_DURACAO_MAXIMA_HORAS = int(os.getenv("SESSAO_DURACAO_MAXIMA_HORAS", "8"))

# Limite de tentativas de login (RN32): depois de X senhas erradas seguidas,
# o usuário fica bloqueado por Y minutos.
LOGIN_TENTATIVAS_MAXIMAS = int(os.getenv("LOGIN_TENTATIVAS_MAXIMAS", "5"))
LOGIN_BLOQUEIO_MINUTOS = int(os.getenv("LOGIN_BLOQUEIO_MINUTOS", "15"))

# Modo debug: NUNCA deixar true em produção (AlwaysData)
FLASK_DEBUG = _bool("FLASK_DEBUG")

# Fuso horário da barbearia. O servidor da AlwaysData pode estar em outro
# fuso, então todas as comparações com "agora" usam este fuso.
FUSO_HORARIO = ZoneInfo(os.getenv("APP_TIMEZONE", "America/Sao_Paulo"))

# Limites das regras de negócio (ver docs/planejamento.md)
DIAS_MAXIMOS_ANTECEDENCIA = int(os.getenv("DIAS_MAXIMOS_ANTECEDENCIA", "30"))  # RN02
MAXIMO_SERVICOS_POR_AGENDAMENTO = 4  # RN08
INTERVALO_GRADE_MINUTOS = 15  # passo entre horários oferecidos (09:00, 09:15, 09:30...)
TAMANHO_MINIMO_SENHA = 8  # RN18

# Expediente criado automaticamente quando o dono cadastra um barbeiro.
# dia_semana: 1 = segunda ... 7 = domingo. Segunda a sábado, com almoço.
EXPEDIENTE_PADRAO = [
    (dia, inicio, fim)
    for dia in (1, 2, 3, 4, 5, 6)
    for inicio, fim in (("09:00", "12:00"), ("13:30", "19:00"))
]

# Fotos dos barbeiros (RF15). Ficam fora da pasta frontend e não vão para
# o GitHub (.gitignore); na AlwaysData a pasta é criada na primeira foto.
PASTA_FOTOS = os.getenv(
    "PASTA_FOTOS",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads", "barbeiros"),
)
TAMANHO_MAXIMO_FOTO = 2 * 1024 * 1024  # RN24 - 2 MB

# Nome usado na mensagem de confirmação pelo WhatsApp (RF09)
NOME_EMPRESA = os.getenv("NOME_EMPRESA", "BAVARUS Barbeiros")

# Cancelamento pelo próprio cliente, sem login (RF21, RN38 a RN40)
# Endereço do site usado no link que vai na mensagem do WhatsApp.
# Vazio = usa o endereço por onde o painel foi aberto (ex.: http://127.0.0.1:5000).
ENDERECO_SITE = os.getenv("ENDERECO_SITE", "").strip().rstrip("/")
# WhatsApp da barbearia (com DDD, só números). Aparece no botão "Falar com a
# barbearia" quando falta pouco para o horário e o site não deixa mais cancelar.
# Vazio: o botão abre o WhatsApp com a mensagem pronta, sem conversa escolhida.
WHATSAPP_BARBEARIA = "".join(c for c in os.getenv("WHATSAPP_BARBEARIA", "") if c.isdigit())
# RN38 - o cliente cancela pelo site até X horas antes do horário
CANCELAMENTO_ANTECEDENCIA_HORAS = int(os.getenv("CANCELAMENTO_ANTECEDENCIA_HORAS", "2"))
# RN40 - telefone + código: depois de X códigos errados, bloqueia por Y minutos
CODIGO_TENTATIVAS_MAXIMAS = int(os.getenv("CODIGO_TENTATIVAS_MAXIMAS", "5"))
CODIGO_BLOQUEIO_MINUTOS = int(os.getenv("CODIGO_BLOQUEIO_MINUTOS", "15"))
