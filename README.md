# BAVARUS Barbeiros — Agendamento Online

Aplicação web para a BAVARUS Barbeiros, em Fraiburgo. O cliente escolhe barbeiro, serviços, data e horário e reserva o atendimento sozinho. Cada barbeiro entra no painel com o próprio usuário, vê só a própria agenda e confirma os clientes: ao confirmar, o WhatsApp da barbearia abre na conversa do cliente com a mensagem pronta. O dono (administrador) vê a agenda de todos e cadastra a equipe.

**Aluno:** Eduardo Schulze
**Curso:** Jovem Programador — Fraiburgo · Projeto Final UC2 e UC3

| Entrega | Link |
|---|---|
| Miro (planejamento) | https://miro.com/app/board/uXjVH0Nhr3Q=/ |
| GitHub | https://github.com/Eduardoschulze/bavarus-barbearia |
| Aplicação publicada (AlwaysData) | https://eduardoschulze.alwaysdata.net (painel da equipe: https://eduardoschulze.alwaysdata.net/painel) |

## Telas

_Telas com dados de exemplo._

| Início | Agendamento |
|---|---|
| ![Tela inicial com o botão Agende seu horário agora](docs/telas/1-inicio.png) | ![Escolha da data e do horário livre](docs/telas/2-agendamento.png) |

| Agenda da equipe | Relatório do dono |
|---|---|
| ![Painel com a agenda do dia](docs/telas/3-agenda.png) | ![Relatório por período](docs/telas/4-relatorio.png) |

## Objetivo

Acabar com os conflitos de horário e as trocas de mensagem para marcar atendimentos. O cliente só consegue escolher horários realmente livres, cada barbeiro tem a própria agenda organizada e a confirmação para o cliente é feita com um clique.

## Funcionalidades principais

- **RF01–RF02:** lista de barbeiros e serviços ativos, com preço e duração.
- **RF03:** horários livres calculados pela duração total dos serviços, pelo expediente, pelos bloqueios e pelos agendamentos já existentes.
- **RF04–RF05:** agendamento com nome, WhatsApp e forma de pagamento, resumo antes de reservar e tela de reserva realizada.
- **RF06:** login de barbeiros e do administrador (`/painel`), cada um com usuário e senha; 5 senhas erradas seguidas bloqueiam o usuário por 15 minutos. Atualizar a página não pede a senha de novo; enquanto a pessoa usa o painel ele continua aberto, e depois de 15 minutos sem uso sai sozinho (com aviso 1 minuto antes).
- **RF07–RF09:** barbeiro vê a própria agenda (atalhos Hoje/Amanhã), muda o status e, ao confirmar, o WhatsApp abre com a mensagem pronta para o cliente (link `wa.me`, sem API).
- **RF10:** bloqueio de horários (folga, compromisso, feriado).
- **RF11–RF13:** administrador vê a agenda de todos e cadastra/inativa barbeiros.
- **RF14:** "Sem preferência" — o cliente vê os horários de todos os barbeiros e o servidor escolhe quem atende (o livre com menos atendimentos no dia).
- **RF15:** foto de cada barbeiro, enviada pelo administrador no painel, aparece na escolha do barbeiro.
- **RF16:** agenda de um período: atalhos Hoje, Amanhã, Esta semana, Este mês e Mês que vem, com os atendimentos separados por dia.
- **RF17:** relatório do administrador: período (ou Mês passado, Este mês...), barbearia inteira ou um barbeiro, filtro por forma de pagamento; lista tudo o que foi feito e, no final, o total de cada serviço (Corte = 56, Barba = 85...), de cada forma de pagamento e de cada barbeiro. Pode ser impresso ou salvo em PDF.
- **RF18:** o cliente escolhe a forma de pagamento ao agendar (Pix, dinheiro, débito ou crédito — paga na barbearia); o barbeiro pode corrigir no painel.
- **RF19:** atendimento de balcão — quem chegou sem agendar é registrado no painel (nome, serviços, forma de pagamento e hora); entra na agenda como concluído, ocupa o horário e conta no relatório.
- **RF20:** cancelar pede o motivo e abre o WhatsApp com o aviso pronto para o cliente; inativar um barbeiro cancela os horários futuros dele e mostra a lista de clientes para avisar.
- **RF21:** o cliente cancela o próprio horário, **sem login**, em "Meus agendamentos" (topo do site): no mesmo celular o horário aparece sozinho; em outro, com telefone + código de 4 caracteres (mostrado na confirmação); ou pelo link da mensagem de confirmação do WhatsApp. Até 2 horas antes; depois disso, botão para falar com a barbearia. O horário fica livre na hora.

### Tela de entrada

Ao abrir o site, o cliente vê o nome BAVARUS no fundo e um botão verde grande **"Agende seu horário agora"**. Ao clicar, os barbeiros (com foto) aparecem na mesma tela; depois de escolher, a entrada vira uma faixa com o barbeiro escolhido e as próximas etapas aparecem logo abaixo. Funciona no computador e no celular.

### Perfis de acesso

| Ação | Cliente | Barbeiro | Administrador |
|---|:---:|:---:|:---:|
| Ver horários livres e agendar | ✅ | ✅ | ✅ |
| Ver a agenda | ❌ | só a própria | todas |
| Confirmar / concluir / cancelar | ❌ | só os próprios | todos |
| Bloquear horários | ❌ | só na própria agenda | qualquer agenda ou a barbearia toda |
| Cadastrar / inativar barbeiros | ❌ | ❌ | ✅ |
| Enviar / remover foto de barbeiro | ❌ | ❌ | ✅ |
| Corrigir a forma de pagamento | ❌ | só os próprios | todos |
| Registrar atendimento de balcão | ❌ | só na própria agenda | em qualquer agenda |
| Ver o relatório | ❌ | ❌ | ✅ |
| Cancelar o próprio horário (link ou telefone + código, até 2 h antes) | ✅ sem login | — | — |

As permissões são verificadas no servidor (`services/permissoes.py`): chamar uma rota sem permissão devolve 401 ou 403.

As 40 regras de negócio, jornadas, fluxos, telas e o modelo do banco estão em [`docs/planejamento.md`](docs/planejamento.md).

## Tecnologias

Python 3 · Flask · MySQL/MariaDB (`mysql-connector-python`) · HTML, CSS e JavaScript · `werkzeug.security` (hash de senha) · WhatsApp click-to-chat (`wa.me`) · pytest · Git/GitHub · AlwaysData

## Estrutura

```
├── app.py                     # cria a aplicação Flask e trata os erros
├── wsgi.py                    # entrada usada pela AlwaysData
├── config.py                  # lê as variáveis de ambiente (.env)
├── configurar_banco.py        # cria o banco e as tabelas (ou roda as migrações que faltam)
├── criar_admin.py             # cria o dono (ADMIN) uma única vez
├── routes/
│   ├── publico.py             # API do cliente (sem login)
│   └── painel.py              # API do painel (login + permissões)
├── services/
│   ├── permissoes.py          # o que cada perfil pode fazer
│   ├── usuarios.py            # login e cadastro de barbeiros
│   ├── sessoes.py             # sessão do painel: token, Sair, 15 min sem uso, 8 h
│   ├── validacoes.py          # validações e regras de negócio
│   ├── agenda.py              # horários livres, expediente e conflitos
│   ├── agendamentos.py        # criar agendamento, agenda do dia/período, status, pagamento
│   ├── periodos.py            # Esta semana, Este mês, Mês que vem, Mês passado
│   ├── relatorios.py          # relatório do admin e totais por serviço/pagamento/barbeiro
│   ├── bloqueios.py           # bloquear e liberar horários
│   ├── whatsapp.py            # mensagem e link wa.me de confirmação
│   ├── fotos.py               # foto dos barbeiros (só o admin)
│   └── erros.py               # ErroNegocio (mensagem + código HTTP)
├── database/
│   ├── conexao.py             # conexão e transação (commit/rollback)
│   ├── schema.sql             # criação das 8 tabelas
│   ├── seed.sql               # serviços iniciais
│   ├── migracao-fotos.sql     # só para quem já tinha o banco da versão 2
│   ├── migracao-sessoes.sql   # só para quem já tinha o banco da versão 3
│   ├── migracao-pagamento.sql # só para quem já tinha o banco da versão 4
│   ├── migracao-login.sql     # só para quem já tinha o banco da versão 4 (depois do anterior)
│   ├── migracao-balcao.sql    # só para quem já tinha o banco da versão 5 (balcão e motivo do cancelamento)
│   └── migracao-segunda.sql   # expediente passa a ser de segunda a sábado (copia terça para segunda)
├── frontend/                  # index.html (cliente), painel.html (equipe), css, js
├── uploads/barbeiros/         # fotos enviadas pelo painel (criada sozinha, fora do Git)
├── tests/                     # testes automáticos (pytest)
└── docs/                      # planejamento, registro de IA, publicação, checklist
```

## Como rodar localmente

1. Ligue o MySQL/MariaDB (no XAMPP: botão **Start** do MySQL).
2. Crie o ambiente virtual e instale as dependências:
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows  (Linux/Mac: source venv/bin/activate)
   pip install -r requirements-dev.txt
   ```
3. Copie `.env.example` para `.env` e preencha os valores (no XAMPP o padrão é `DB_USER=root` e `DB_PASSWORD=` vazio).
   Crie o banco, as tabelas e os serviços com um comando só (se o banco já existir de uma versão anterior, ele roda só as migrações que faltam):
   ```bash
   python configurar_banco.py
   ```
   _(Ou à mão: `CREATE DATABASE bavarus CHARACTER SET utf8mb4`, depois `database/schema.sql` e `database/seed.sql`.)_
4. Crie o administrador (o dono). A senha é digitada no terminal e só o hash vai para o banco:
   ```bash
   python criar_admin.py
   ```
5. Rode a aplicação:
   ```bash
   python app.py
   ```
   Cliente: http://127.0.0.1:5000 · Painel: http://127.0.0.1:5000/painel
   No painel, o dono cadastra os outros barbeiros na aba **Barbeiros** e envia a foto de cada um em **Enviar foto**. Há duas fotos de exemplo em `docs/fotos-exemplo/` para testar.

   > Já tinha o banco de uma versão anterior? O `python configurar_banco.py` faz isto sozinho. À mão, rode uma vez, na ordem, só os que faltam:
   > `mysql -u root -p bavarus < database/migracao-fotos.sql` (banco da versão 2, cria o campo da foto) e
   > `mysql -u root -p bavarus < database/migracao-sessoes.sql` (banco da versão 3, cria a tabela `sessoes`) e
   > `mysql -u root -p bavarus < database/migracao-pagamento.sql` e `mysql -u root -p bavarus < database/migracao-login.sql`
   > e, vindo da versão 5, `mysql -u root -p bavarus < database/migracao-balcao.sql`
   > e, vindo da versão 6, `mysql -u root -p bavarus < database/migracao-cancelamento-cliente.sql` — depois rode `python configurar_banco.py` para criar o link e o código dos horários que já estavam marcados (ele faz tudo isso sozinho)
   > (banco da versão 4: criam o campo `forma_pagamento` e os campos do limite de tentativas de login).
6. Rode os testes:
   ```bash
   python -m pytest
   ```

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/health` | Verifica se a aplicação está no ar |
| GET | `/api/barbeiros` | Barbeiros ativos (com `foto_url`) |
| GET | `/api/servicos` | Serviços ativos |
| GET | `/api/disponibilidade?barbeiro_id=&data=&servico_ids=1,2` | Horários livres (`barbeiro_id=qualquer` = Sem preferência) |
| POST | `/api/agendamentos` | Cria um agendamento (`forma_pagamento`: PIX, DINHEIRO, DEBITO ou CREDITO) |
| POST | `/api/meus-agendamentos` | Horários que ainda não passaram, a partir dos tokens guardados no celular (`{"tokens": [...]}`) |
| POST | `/api/meus-agendamentos/codigo` | Mesma coisa por telefone + código (`{"telefone", "codigo"}`); 5 erros bloqueiam 15 min |
| GET · POST | `/api/cancelamento/<token>` | Vê o horário / cancela (`{"motivo"}` opcional), até 2 h antes |
| GET | `/cancelar/<token>` · `/meus-agendamentos` | Abre o site já em "Meus agendamentos" |
| POST | `/api/painel/login` · `/api/painel/logout` | Login (devolve o token da sessão) e logout (apaga a sessão). As outras rotas do painel exigem o cabeçalho `Authorization: Bearer <token>` |
| GET | `/api/painel/eu` | Quem está logado (também renova o prazo de 15 min) |
| GET | `/api/painel/agendamentos?data=` ou `?periodo=semana` (hoje, amanha, semana, mes, proximo_mes) ou `?de=&ate=`, mais `&barbeiro_id=` | Agenda do dia ou do período (barbeiro: só a própria) |
| PATCH | `/api/painel/agendamentos/<id>` | Altera o status; ao confirmar devolve `whatsapp_link` |
| PATCH | `/api/painel/agendamentos/<id>/pagamento` | Corrige a forma de pagamento |
| GET | `/api/painel/relatorio?de=&ate=&barbeiro_id=&forma_pagamento=` (ou `periodo=mes_passado`) | Relatório com os totais (só admin) |
| GET · POST | `/api/painel/bloqueios` | Lista e cria bloqueios |
| DELETE | `/api/painel/bloqueios/<id>` | Remove bloqueio |
| GET · POST | `/api/painel/barbeiros` | Lista e cadastra barbeiros (só admin) |
| PATCH | `/api/painel/barbeiros/<id>` | Ativa/inativa barbeiro (só admin) |
| PUT · DELETE | `/api/painel/barbeiros/<id>/foto` | Envia (corpo = a imagem) ou remove a foto (só admin) |
| GET | `/fotos/barbeiros/<arquivo>` | Foto pública do barbeiro |

Todo erro volta como `{"erro": "mensagem"}`, com o código HTTP correspondente (400, 401, 403, 404, 409, 413, 415, 422, 503).

## Segurança

- Cada usuário do painel tem a própria senha, guardada só como hash. Nenhuma senha fica no código, no `seed.sql` ou no GitHub.
- O painel fica no mesmo site, em `/painel` (`/admin` leva para lá). O que protege não é esconder o endereço, e sim o login e as permissões no servidor.
- Limite de tentativas: 5 senhas erradas seguidas bloqueiam aquele usuário por 15 minutos, mesmo que depois ele digite a senha certa (RN32). Ajustável no `.env` (`LOGIN_TENTATIVAS_MAXIMAS`, `LOGIN_BLOQUEIO_MINUTOS`).
- Permissões verificadas no servidor a cada requisição; barbeiro inativado perde o acesso na hora.
- Sessão do painel: o token fica no navegador e só o hash dele no banco; 15 minutos sem uso (ou 8 horas) e o servidor recusa o token, mesmo que alguém tenha copiado. "Sair" invalida na hora.
- Cancelamento pelo cliente: o link usa um token aleatório de 32 caracteres (nunca o número do agendamento); o código curto só funciona junto com o telefone e tem limite de 5 tentativas; a mensagem de erro não revela se o telefone é cliente da barbearia.
- Configurações sensíveis ficam só no `.env` (local) ou nas variáveis da AlwaysData. O `.env` está no `.gitignore`.
- Fotos: o servidor confere o tipo pelos bytes do arquivo (JPG, PNG ou WEBP, até 2 MB) e gera o nome do arquivo; ninguém grava fora da pasta de fotos.
- Detalhes técnicos de erro vão apenas para o log do servidor.
- O `debug` do Flask fica desligado por padrão (`FLASK_DEBUG=false`).

## Documentação

- [Planejamento (base do Miro)](docs/planejamento.md)
- [Registro do uso de IA](docs/registro-uso-ia.md)
- [Publicação na AlwaysData](docs/publicacao-alwaysdata.md)
- [Checklist de entrega](docs/checklist-entrega.md)
- [Planejamento no Miro](docs/miro/LEIAME.md) (link do quadro)
