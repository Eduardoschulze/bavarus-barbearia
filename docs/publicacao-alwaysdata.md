# Publicação na AlwaysData (Etapa 3)

> Só publique a versão final depois da homologação da Etapa 2 pelo professor.

## 1. Banco de dados

1. No painel da AlwaysData, crie um banco **MySQL** e um usuário com acesso a ele.
2. Anote host, usuário, senha e nome do banco: eles vão para as variáveis de ambiente.
3. Abra o phpMyAdmin (ou conecte por SSH) e execute, nesta ordem:
   - `database/schema.sql`
   - `database/seed.sql` (depois de ajustar os serviços e preços reais)
4. Se o banco já existia de uma versão anterior, não rode o `schema.sql` de novo:
   rode só as migrações que faltam (`migracao-fotos.sql` para a versão 2,
   `migracao-sessoes.sql` para a versão 3, `migracao-pagamento.sql` e depois
   `migracao-login.sql` para a versão 4).

## 2. Arquivos e dependências

Acesse por SSH e clone o repositório:

```bash
git clone https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git ~/bavarus
cd ~/bavarus
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

Crie o administrador (o dono) no banco de produção. As variáveis do banco
precisam estar disponíveis no terminal (crie um `.env` só no servidor, que não vai para o GitHub):

```bash
python criar_admin.py
```

Na AlwaysData, use sempre `python` (e não `python3`).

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
```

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
