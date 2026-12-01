# Publicação na AlwaysData (Etapa 3)

**Publicado em 29/11/2026:** https://eduardoschulze.alwaysdata.net — banco `eduardoschulze_bavarus`, código em `~/bavarus`, site Python WSGI (`bavarus/wsgi.py`, virtualenv `bavarus/venv`). No plano grátis a conta tem um endereço só; o site antigo "Meu Olá – Agenda" foi movido para `/meuola-antigo`.

Para atualizar depois de uma mudança no GitHub: no SSH, `cd ~/bavarus && git pull && source venv/bin/activate && python configurar_banco.py` (roda só as migrações que faltam, ex.: `migracao-cancelamento-cliente.sql` da versão 7, e cria o link de cancelamento dos horários que já estavam marcados) e reinicie o site em Web > Sites.

> Homologação (Apresentação 2) feita em 26/11/2026; ajustes pedidos já incluídos na versão 5.

## 1. Banco de dados (no painel da AlwaysData)

1. Em **Bancos de dados > MySQL**, crie um banco (ex.: `SEU_USUARIO_bavarus`)
   e um usuário com acesso a ele.
2. Anote host (`mysql-SEU_USUARIO.alwaysdata.net`), usuário, senha e nome do banco.
   As tabelas são criadas no passo 2, pelo `configurar_banco.py` (não precisa do phpMyAdmin).

## 2. Arquivos, dependências e tabelas (pelo SSH)

Em **Acesso remoto > SSH**, ative o acesso e entre pelo terminal (ou pelo
"SSH pelo navegador" do painel):

```bash
git clone https://github.com/Eduardoschulze/bavarus-barbearia.git ~/bavarus
cd ~/bavarus
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
nano .env        # preencha DB_HOST, DB_USER, DB_PASSWORD, DB_NAME e FLASK_SECRET_KEY
python configurar_banco.py   # cria as 8 tabelas e os serviços
python criar_admin.py        # cria o dono (administrador)
```

O `.env` fica só no servidor (está no `.gitignore`). Na AlwaysData, use sempre
`python` (e não `python3`). Para gerar a `FLASK_SECRET_KEY`:
`python -c "import secrets; print(secrets.token_hex(32))"`.

Antes de rodar o `configurar_banco.py`, confira em `database/seed.sql` se os
serviços, preços e durações são os reais da barbearia.

**Fotos dos barbeiros:** ficam em `~/bavarus/uploads/barbeiros/` (a pasta é criada
na primeira foto enviada pelo painel). Ela não vai para o GitHub, então um
`git pull` não apaga as fotos. Depois de publicar, entre no painel como dono e
envie a foto de cada barbeiro na aba **Barbeiros**.

## 3. Site

Em **Web > Sites**, adicione um site:

| Campo | Valor |
|---|---|
| Type | Python WSGI |
| Application path | `/home/SEU_USUARIO/bavarus/wsgi.py` |
| Working directory | `/home/SEU_USUARIO/bavarus` |
| Virtualenv directory | `/home/SEU_USUARIO/bavarus/venv` |
| Environment variables | as variáveis abaixo |

Variáveis de ambiente (os mesmos nomes do `.env.example`):

```
DB_HOST=mysql-SEU_USUARIO.alwaysdata.net
DB_PORT=3306
DB_USER=...
DB_PASSWORD=...
DB_NAME=...
FLASK_SECRET_KEY=...
SESSION_COOKIE_SECURE=true
FLASK_DEBUG=false
SESSAO_INATIVIDADE_MINUTOS=15
SESSAO_DURACAO_MAXIMA_HORAS=8
APP_TIMEZONE=America/Sao_Paulo
NOME_EMPRESA=BAVARUS Barbeiros
ENDERECO_SITE=https://eduardoschulze.alwaysdata.net
WHATSAPP_BARBEARIA=
CANCELAMENTO_ANTECEDENCIA_HORAS=2
```

`ENDERECO_SITE` é o começo do link de cancelamento que vai na mensagem do
WhatsApp (versão 7). `WHATSAPP_BARBEARIA` (com DDD, só números) aparece no
botão "Falar com a barbearia" quando faltam menos de 2 horas; vazio, o botão
abre o WhatsApp com a mensagem pronta e o cliente escolhe a conversa.

Confira no painel o host exato do MySQL. Os valores ficam só na AlwaysData, nunca no GitHub.

## 4. Testes pela URL pública

| Teste | Resultado esperado |
|---|---|
| `https://SEU_SITE/api/health` | `{"status": "ok"}` |
| `https://SEU_SITE/api/barbeiros` | lista de barbeiros do banco de produção |
| Página inicial | agendamento completo até a confirmação |
| `/painel` como barbeiro | vê só a própria agenda; "Confirmar" abre o WhatsApp com a mensagem |
| `/painel` como admin | vê todas as agendas, cadastra barbeiro, bloqueia feriado |
| Barbeiro chamando `/api/painel/barbeiros` | 403 |
| Barbeiro chamando `/api/painel/relatorio?periodo=mes` | 403 |
| Errar a senha 5 vezes no `/painel` | 5ª: "bloqueado por 15 minutos"; nem a senha certa entra até passar o tempo |
| `https://SEU_SITE/admin` | abre o login do painel (`/painel`) |
| Agendar no mesmo horário duas vezes | segunda tentativa recusada |
| Entrar no `/painel`, clicar em BAVARUS e voltar ao `/painel` | pede login de novo |
| Deixar o painel parado 14 minutos | aparece "Você ainda está aí?"; sem resposta, volta para o login |

## 5. Problemas comuns

- **Erro 503 "Não foi possível acessar o banco"**: confira host, usuário, senha e nome do banco nas variáveis do site.
- **Erro ao iniciar o site**: veja o log em `$HOME/admin/logs/uwsgi/[id].log` (o `[id]` aparece em Web > Sites).
- **Mudou variáveis ou código**: reinicie o site no painel.
- **Horários "errados"**: confira `APP_TIMEZONE=America/Sao_Paulo`.

## 6. WhatsApp

Não há nada para configurar no servidor: a confirmação usa o link `wa.me`,
que abre o WhatsApp instalado no aparelho do barbeiro. Para a mensagem sair
pelo número da BAVARUS, o WhatsApp (ou WhatsApp Business) da barbearia precisa
estar conectado no celular ou no WhatsApp Web do computador usado no painel.

## 7. Depois de publicar

Atualize o GitHub com a versão final homologada e coloque o link do site no README.
