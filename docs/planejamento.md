# Planejamento — BAVARUS Barbeiros (base para o Miro)

> Este arquivo reúne todas as áreas que o enunciado exige no Miro (seção 4.1).
> Use-o como rascunho para montar o quadro e, ao final, exporte o Miro para
> `docs/miro/` (PDF ou imagem), como pede a seção 7.4.

---

## 1. Identificação

| Item | Conteúdo |
|---|---|
| Projeto | BAVARUS Barbeiros — Agendamento Online |
| Aluno | Eduardo Schulze |
| Curso | Jovem Programador — Fraiburgo · UC2 e UC3 |
| Descrição curta | Site em que o cliente escolhe barbeiro, serviços, data e horário e reserva o atendimento. Cada barbeiro entra no painel, vê a própria agenda e confirma os clientes: ao confirmar, o WhatsApp da barbearia abre na conversa do cliente com a mensagem de confirmação pronta. O dono administra a equipe. |

## 2. Problema e objetivo

**Problema:** os agendamentos da barbearia são feitos por mensagem e telefone. Isso gera conflito de horários, demora nas respostas, esquecimento de confirmar o cliente e dificuldade para saber o faturamento previsto do dia.

**Objetivo:** permitir que o cliente reserve sozinho, a qualquer hora, apenas horários realmente livres; dar a cada barbeiro a própria agenda organizada; e tornar a confirmação para o cliente rápida (um clique + enviar no WhatsApp).

## 3. Público-alvo

- **Clientes da BAVARUS:** pessoas da cidade que querem marcar corte, barba e outros serviços pelo celular.
- **Barbeiros:** usam o painel para ver a própria agenda, confirmar clientes e bloquear horários (folga, compromisso).
- **Dono da barbearia (administrador):** também atende, vê a agenda de todos e cadastra a equipe.

## 4. Perfis de acesso

O sistema tem 3 perfis. A tela esconde o que o perfil não pode usar, mas **quem barra de verdade é o servidor** (`services/permissoes.py`): se alguém chamar a rota diretamente, recebe 401 (sem login) ou 403 (perfil sem permissão).

| Ação | Cliente (sem login) | Barbeiro | Administrador (dono) |
|---|:---:|:---:|:---:|
| Ver barbeiros, serviços e horários livres | ✅ | ✅ | ✅ |
| Agendar horário | ✅ | ✅ | ✅ |
| Ver a agenda | ❌ | ✅ só a própria | ✅ de todos |
| Confirmar / concluir / cancelar atendimento | ❌ | ✅ só os próprios | ✅ todos |
| Bloquear e liberar horários | ❌ | ✅ só na própria agenda | ✅ qualquer agenda ou a barbearia inteira |
| Cadastrar, inativar e reativar barbeiros | ❌ | ❌ | ✅ |
| Enviar, trocar e remover a foto dos barbeiros | ❌ | ❌ (nem a própria) | ✅ |
| Escolher a forma de pagamento ao agendar | ✅ | ✅ | ✅ |
| Corrigir a forma de pagamento de um atendimento | ❌ | ✅ só os próprios | ✅ todos |
| Registrar atendimento de balcão (cliente sem agendamento) | ❌ | ✅ só na própria agenda | ✅ em qualquer agenda |
| Cancelar com motivo e avisar o cliente no WhatsApp | ❌ | ✅ só os próprios | ✅ todos |
| Ver e cancelar o próprio horário em "Meus agendamentos" (link secreto ou telefone + código, até 2 h antes) | ✅ só os próprios, sem login | — | — |
| Ver o relatório (barbearia, barbeiro, forma de pagamento) | ❌ | ❌ | ✅ |

O que **ninguém** pode fazer: excluir agendamentos ou barbeiros com histórico (só inativar/cancelar), voltar um status final, ver a senha de alguém.

## 5. Requisitos funcionais

| Código | Requisito |
|---|---|
| RF01 | Listar os barbeiros ativos para o cliente escolher. |
| RF02 | Listar os serviços ativos com preço e duração. |
| RF03 | Consultar os horários disponíveis de um barbeiro em uma data, de acordo com a duração total dos serviços escolhidos. |
| RF04 | Realizar o agendamento informando nome e telefone (WhatsApp) do cliente e a forma de pagamento (RF18). |
| RF05 | Exibir o resumo do agendamento (barbeiro, serviços, data, horário, forma de pagamento, duração e valor total) antes de reservar e a tela de reserva realizada depois. |
| RF06 | Permitir login e logout de barbeiros e do administrador, cada um com o próprio usuário e senha. Atualizar a página não pede a senha de novo; o painel sai sozinho depois de 15 minutos sem uso (RN25–RN27). |
| RF07 | Permitir ao barbeiro consultar a própria agenda de uma data, com atalhos "Hoje" e "Amanhã" (e de um período — RF16). |
| RF08 | Permitir alterar o status de um atendimento (confirmar, concluir, cancelar). |
| RF09 | Ao confirmar um atendimento, abrir o WhatsApp da barbearia na conversa do cliente com a mensagem de confirmação pronta (nome, data, horário, serviços e barbeiro), sem API paga. |
| RF10 | Permitir bloquear e liberar horários da agenda (folga, compromisso, feriado). |
| RF11 | Permitir ao administrador consultar a agenda de todos os barbeiros, com filtro por barbeiro e totais do dia. |
| RF12 | Permitir ao administrador cadastrar barbeiros com usuário e senha inicial. |
| RF13 | Permitir ao administrador inativar e reativar barbeiros. |
| RF14 | Permitir ao cliente agendar "Sem preferência" de barbeiro: ele vê os horários em que qualquer barbeiro está livre e o sistema escolhe quem vai atender. |
| RF15 | Permitir ao administrador enviar, trocar e remover a foto de cada barbeiro, que aparece para o cliente na escolha do barbeiro. |
| RF16 | Permitir consultar a agenda de um período, além de um dia: atalhos "Hoje", "Amanhã", "Esta semana", "Este mês" e "Mês que vem", com os atendimentos separados por dia e os totais do período (RN28). |
| RF17 | Permitir ao administrador gerar um relatório por período (com atalhos "Hoje", "Esta semana", "Este mês", "Mês passado" ou datas livres), da barbearia inteira ou de um barbeiro, e filtrar por forma de pagamento. O relatório lista cada atendimento e, no final, mostra o total de cada serviço (ex.: Corte = 56, Barba = 85), de cada forma de pagamento e de cada barbeiro, com os valores (RN29, RN30). Pode ser impresso ou salvo em PDF. |
| RF18 | Permitir ao cliente escolher a forma de pagamento ao agendar (Pix, dinheiro, cartão de débito ou de crédito), paga na barbearia; o barbeiro pode corrigir no painel se o cliente pagou de outro jeito (RN31). |
| RF19 | Permitir ao barbeiro e ao administrador registrar no painel o **atendimento de balcão** (cliente que chegou sem agendar): nome do cliente, telefone (opcional), serviços feitos, forma de pagamento, data e hora em que começou e, para o admin, qual barbeiro atendeu. O atendimento entra na agenda como concluído, marcado "Balcão", ocupa o horário e conta no relatório (RN33, RN34). |
| RF20 | Ao cancelar um atendimento, exigir o **motivo** e abrir o WhatsApp da barbearia na conversa do cliente com o aviso de cancelamento pronto (data, horário, serviços, barbeiro e motivo). Ao **inativar um barbeiro**, cancelar sozinho os horários futuros dele e mostrar a lista de clientes para avisar, um a um, pelo WhatsApp (RN35, RN36). |
| RF21 | Permitir ao **cliente cancelar o próprio horário, sem login**, em "Meus agendamentos" (link no topo do site): no mesmo celular o horário aparece sozinho; em outro celular, com o telefone e o código curto mostrado na confirmação; ou pelo link que vai na mensagem de confirmação do WhatsApp. O horário volta a ficar livre na hora e aparece no painel como "Cancelado · Pelo cliente". Perto do horário, a tela manda falar com a barbearia (RN38–RN40). |

## 6. Regras de negócio

| Código | Regra | Onde está no código |
|---|---|---|
| RN01 | Não é possível agendar em data ou horário que já passou. Horários passados não são oferecidos. | `validacoes.validar_data_agendamento`, `validar_inicio_futuro`; `agenda.calcular_horarios_livres` |
| RN02 | O agendamento pode ser feito com no máximo 30 dias de antecedência. | `validacoes.validar_data_agendamento` |
| RN03 | O atendimento inteiro (início + duração de todos os serviços) precisa caber em um período de trabalho do barbeiro naquele dia da semana. | `agenda.esta_no_expediente` |
| RN04 | Um barbeiro não pode ter dois atendimentos com horários sobrepostos: ocupam o horário os AGENDADOS, CONFIRMADOS e CONCLUÍDOS (o atendimento de balcão entra concluído e ocupa a cadeira até terminar). Cancelados liberam o horário. Se dois clientes reservarem o mesmo horário ao mesmo tempo, só o primeiro é aceito. | `agendamentos.criar_agendamento` (trava `FOR UPDATE`) |
| RN05 | Horários com bloqueio não podem ser agendados. Bloqueio sem barbeiro vale para a barbearia toda. | `agenda.buscar_ocupacoes` |
| RN06 | O cliente é identificado pelo telefone, que é único. Se o telefone já existe, o cadastro é reaproveitado e o nome é atualizado. | `UNIQUE (telefone)`; `criar_agendamento` |
| RN07 | Nome obrigatório com 3 a 100 caracteres, só letras e espaços. Telefone com DDD, 10 ou 11 dígitos; com 11 dígitos, o número começa com 9. | `validacoes.validar_nome`, `validar_telefone` |
| RN08 | Cada agendamento tem de 1 a 4 serviços diferentes, todos ativos. | `validacoes.validar_ids_servicos` |
| RN09 | Um cliente pode ter no máximo 1 agendamento ativo por dia. | `criar_agendamento` |
| RN10 | Status permitidos: AGENDADO → CONFIRMADO ou CANCELADO; CONFIRMADO → CONCLUIDO ou CANCELADO. CANCELADO e CONCLUIDO são finais (exceção: atendimento de balcão lançado errado pode ser cancelado, RN33). Só é possível concluir depois do horário de início. | `validacoes.validar_transicao_status` |
| RN11 | O preço e a duração de cada serviço ficam gravados no agendamento. Mudar o preço depois não altera agendamentos já feitos. | tabela `agendamento_servicos` |
| RN12 | Barbeiros e serviços inativos não aparecem para o cliente e não são aceitos pelo servidor. Registros com histórico não são excluídos, são inativados. | `ativo = 1` nas consultas; `ON DELETE RESTRICT` |
| RN13 | Todas as rotas `/api/painel/*` (menos o login) só funcionam com login. | `routes/painel.login_required` |
| RN14 | O agendamento (cliente, agendamento e serviços) é gravado em uma única transação: se qualquer etapa falhar, nada é gravado. | `database/conexao.abrir_cursor` (rollback) |
| RN15 | Cada perfil só executa as ações da tabela da seção 4, e isso é validado no servidor. | `services/permissoes.py` |
| RN16 | O barbeiro só vê e altera agendamentos e bloqueios da própria agenda. Mesmo pedindo a agenda de outro, o servidor devolve só a dele; tentar alterar a de outro dá 403. | `permissoes.barbeiro_da_consulta`, `exigir_dono_do_registro` |
| RN17 | Só o administrador cadastra e inativa barbeiros. O usuário de login é único (3 a 30 caracteres, minúsculo). Todo barbeiro cadastrado entra com perfil BARBEIRO: existe um único administrador, o dono. | `permissoes.exigir_admin`; `usuarios.cadastrar_barbeiro`; `UNIQUE (usuario)` |
| RN18 | A senha tem no mínimo 8 caracteres, com letra e número, e é gravada só como hash (nunca a senha). A mensagem de login errado não revela se o usuário existe. | `validacoes.validar_senha`; `usuarios.autenticar` |
| RN19 | Barbeiro inativo não consegue entrar e, se estiver logado, perde o acesso na hora (as sessões dele são apagadas). | `sessoes.validar_sessao` (checado a cada requisição); `usuarios.alterar_situacao` |
| RN20 | O administrador não pode inativar o próprio usuário. | `permissoes.exigir_nao_e_o_proprio` |
| RN21 | Bloqueio: o fim precisa ser depois do início, não pode começar no passado, respeita o limite de 30 dias e não pode cobrir horário que já tem cliente agendado. Bloqueio que já terminou não pode ser removido (histórico). | `validacoes.validar_periodo_bloqueio`; `bloqueios.criar_bloqueio`, `remover_bloqueio` |
| RN22 | O link do WhatsApp só é gerado quando o atendimento passa para CONFIRMADO (e pode ser reenviado enquanto estiver confirmado). A mensagem leva nome, data, horário, serviços e barbeiro do próprio agendamento, para o telefone do cliente com +55. | `services/whatsapp.py`; `agendamentos.atualizar_status` |
| RN23 | "Sem preferência": entre os barbeiros ativos **livres** no horário (expediente, agendamentos e bloqueios conferidos como na RN03–RN05), atende o que tem menos atendimentos ativos no dia; empate pela ordem alfabética. Se ninguém estiver livre, o agendamento é recusado (409). | `agenda.escolher_barbeiro_sem_preferencia`; `agendamentos._escolher_barbeiro` (trava todos os barbeiros ativos com `FOR UPDATE`, sempre na mesma ordem) |
| RN25 | **(mudou na versão 7)** Atualizar a página, ou fechar e abrir o navegador, **não pede a senha de novo** enquanto a sessão valer (RN26): no celular é comum atualizar sem querer. O token fica no navegador (localStorage) e no banco fica só o hash dele. "Sair" encerra a sessão no servidor e apaga o token do navegador: ele deixa de valer na hora, mesmo que alguém o tenha copiado. Saiu em uma aba, as outras abas do painel saem também. | `services/sessoes.py`; `painel.js` (`retomarSessao`, `sairDoPainel`) |
| RN26 | Enquanto a pessoa usa o painel (toca, clica, digita ou rola a tela) a sessão continua aberta: a tela avisa o servidor, no máximo a cada 20 segundos. **Sem uso por 15 minutos, a sessão expira.** Um minuto antes aparece o aviso "Você ainda está aí?" com a contagem, "Continuar conectado" e "Sair agora"; sem resposta, o painel sai sozinho e volta ao login. Mesmo em uso, a sessão expira 8 horas depois do login. Os dois limites são conferidos no servidor e podem ser mudados no `.env`. | `sessoes.sessao_expirada`; `config.SESSAO_INATIVIDADE_MINUTOS`, `SESSAO_DURACAO_MAXIMA_HORAS`; `painel.js` (aviso) |
| RN27 | Nada do painel fica guardado no navegador: a página e as respostas da API vêm com `Cache-Control: no-store` (o botão Voltar não mostra a agenda depois de sair), os dados são apagados da tela ao sair e o painel não pode ser aberto dentro de outro site (`X-Frame-Options: DENY`). | `routes/painel.nao_guardar_em_cache`; `app.pagina_painel`; `painel.js` (`limparDadosDaTela`) |
| RN28 | Agenda por período: "Esta semana" vai de segunda a domingo da semana atual; "Este mês" e "Mês que vem" vão do dia 1 ao último dia do mês (fevereiro e virada do ano incluídos). As datas são calculadas no servidor, no fuso da barbearia. Uma consulta da agenda cobre no máximo 62 dias e a data final não pode ser antes da inicial. O barbeiro continua vendo só a própria agenda (RN16). | `services/periodos.py`; `agendamentos.listar_agenda` |
| RN29 | No relatório, entram na soma (quantidade de serviços, faturamento, totais por pagamento e por barbeiro) só os atendimentos **confirmados ou concluídos**. Cancelados e ainda não confirmados aparecem na lista, mas ficam fora da soma e são contados à parte. O valor de cada serviço é o preço gravado no agendamento (RN11), não o preço atual. Serviços que não foram feitos aparecem com zero. | `relatorios.montar_totais` |
| RN30 | Só o administrador vê o relatório (403 para o barbeiro). O período pode ter no máximo 1 ano (366 dias). Barbeiros inativados continuam no filtro, porque o histórico deles vale. | `relatorios.gerar_relatorio`; `permissoes.exigir_admin` |
| RN31 | A forma de pagamento é obrigatória no agendamento e só aceita Pix, Dinheiro, Cartão de débito ou Cartão de crédito. O barbeiro pode corrigir a forma de pagamento dos próprios atendimentos (o admin, de todos), menos de atendimentos cancelados. Agendamentos feitos antes da versão 5 ficam como "Não informado". | `validacoes.validar_forma_pagamento`; `agendamentos.atualizar_forma_pagamento` |
| RN32 | Limite de tentativas de login: 5 senhas erradas **seguidas** bloqueiam aquele usuário (barbeiro ou admin) por 15 minutos. Durante o bloqueio, nem a senha certa entra e a tela mostra quantos minutos faltam. Acertar a senha zera a contagem. Usuário que não existe recebe sempre a mesma mensagem ("Usuário ou senha incorretos."), para não revelar quem existe. A contagem é gravada no banco antes de responder (não se perde no rollback). Os dois números podem ser mudados no `.env`. | `usuarios.autenticar`, `registrar_senha_errada`, `minutos_de_bloqueio_restantes`; `config.LOGIN_TENTATIVAS_MAXIMAS`, `LOGIN_BLOQUEIO_MINUTOS` |
| RN33 | **Atendimento de balcão:** o barbeiro registra só na própria agenda e o admin em qualquer uma (precisa escolher o barbeiro). Nome, ao menos 1 serviço e forma de pagamento são obrigatórios; o telefone é opcional (se vier, vale a RN07 e usa o cadastro do cliente que já existe). O horário já precisa ter começado (não dá para lançar no futuro: para isso existe o agendamento) e pode ser de até 30 dias atrás. Entra direto como CONCLUIDO, com origem BALCAO, e o preço fica congelado (RN11). Se foi lançado errado, pode ser cancelado com motivo e sai do relatório. | `agendamentos.registrar_balcao`; `validacoes.validar_inicio_balcao`, `validar_telefone_opcional` |
| RN34 | O atendimento de balcão não pode ficar por cima de outro atendimento do mesmo barbeiro (agendado, confirmado ou concluído). O sistema mostra com quem está o horário ("Esse horário já está com João, 09:45 às 10:55"); se o cliente agendado não veio, o barbeiro cancela o agendamento dele (com motivo) e registra de novo. | `agendamentos._primeiro_conflito`; `validacoes.STATUS_OCUPAM_HORARIO` |
| RN35 | **Cancelar exige motivo** (3 a 150 caracteres). O motivo fica gravado no atendimento e aparece na agenda e no relatório. Depois de cancelar, o WhatsApp da barbearia abre na conversa do cliente com a mensagem pronta: data, horário, serviços, barbeiro, o motivo e "Se tiver alguma dúvida ou quiser marcar outro horário, é só responder esta mensagem" (a mensagem sai do WhatsApp da BAVARUS). Enquanto o horário cancelado não passou, a agenda mostra "Avisar cliente no WhatsApp" para reenviar. Cliente sem telefone (só no balcão) não tem aviso. | `agendamentos.atualizar_status`; `whatsapp.montar_mensagem_cancelamento`; `validacoes.validar_motivo` |
| RN36 | **Inativar um barbeiro cancela os horários futuros dele** (agendados e confirmados que ainda não começaram), na mesma transação, com o motivo "Inatividade do barbeiro". Antes de inativar, o painel avisa quantos horários serão cancelados; depois, mostra a lista de clientes, cada um com o botão do WhatsApp com o aviso pronto. Atendimentos que já aconteceram não mudam (o histórico continua no relatório). | `usuarios.alterar_situacao`; `agendamentos.cancelar_futuros_do_barbeiro` |
| RN37 | **Dia em que a barbearia não abre:** os dias de atendimento vêm do expediente dos barbeiros ativos (segunda a sábado). Se o cliente escolher um dia fechado (ex.: domingo), a tela mostra só o aviso "A BAVARUS Barbeiros não abre aos domingos. Atendemos de segunda a sábado: escolha outro dia." e **não mostra** os horários, os dados do cliente nem o resumo. Se o barbeiro escolhido não atende naquele dia, o aviso diz isso e sugere outro dia ou outro barbeiro. Dia aberto mas sem nenhum horário livre: "Não há horários livres nesta data. Escolha outro dia." (ou "Não há mais horários livres hoje."). Embaixo do campo de data aparece "Atendemos de segunda a sábado. Escolha um dia de hoje até DD/MM." | `agendamentos.consultar_disponibilidade`; `agenda.dias_de_atendimento`, `descrever_dias`; rota `/api/funcionamento` |
| RN38 | **O cliente cancela pelo site até 2 horas antes** do horário (agendado ou confirmado). Com menos de 2 horas, a tela mostra "o cancelamento precisa ser feito com a barbearia" e o botão "Falar com a barbearia no WhatsApp" (mensagem pronta; enquanto o número da barbearia não estiver no `.env`, o WhatsApp abre e o cliente escolhe a conversa). Horário que já passou, concluído ou já cancelado não pode ser cancelado. O motivo é opcional e escolhido de uma lista; fica gravado como "Cancelado pelo cliente: ...". Quem cancelou (barbearia ou cliente) e quando ficam gravados. | `cancelamento_cliente.situacao_do_cancelamento`, `cancelar_pelo_cliente`; `config.CANCELAMENTO_ANTECEDENCIA_HORAS` |
| RN39 | **Link secreto de cancelamento:** cada agendamento ganha um token aleatório de 32 caracteres (`secrets`), único no banco. O link `/cancelar/<token>` vai na mensagem de confirmação do WhatsApp e o token fica guardado no celular de quem agendou (localStorage), para "Meus agendamentos" mostrar o horário sem digitar nada. Nunca se usa o id do agendamento no link (trocar o número cancelaria o horário de outra pessoa). A página não manda o link para outros sites (`Referrer-Policy: no-referrer`) e o painel não mostra o token. | `cancelamento_cliente.gerar_token`, `buscar_por_token`; `whatsapp.link_de_cancelamento` |
| RN40 | **Telefone + código curto** (outro celular): o código tem 4 caracteres sem letras que confundem (sem 0, O, 1, I, L) e aparece bem grande na tela de confirmação, com o aviso para guardar, e na mensagem do WhatsApp. Telefone + código certos mostram os horários do cliente que ainda não passaram. A mensagem de erro é a mesma para telefone sem cadastro e código errado; **5 códigos errados seguidos para o mesmo telefone bloqueiam a busca por 15 minutos**. | `cancelamento_cliente.buscar_por_codigo`, `normalizar_codigo`; colunas `tentativas_codigo`, `codigo_bloqueado_ate` |
| RN24 | Foto do barbeiro: só JPG, PNG ou WEBP de até 2 MB, conferidos pelos primeiros bytes do arquivo (não pelo nome). O nome do arquivo é gerado pelo servidor; a foto antiga é apagada ao trocar. | `services/fotos.py` |

### Relação com as 10 regras gerais do enunciado (seção 5)

| Regra geral | Como foi aplicada |
|---|---|
| 1. Integridade | RN07, RN08, RN18, RN21, RN31 e `NOT NULL` no banco |
| 2. Duplicidade | RN06 (telefone único), RN17 (usuário único), nomes únicos de barbeiro/serviço, serviço repetido recusado (RN08) |
| 3. Relacionamentos | Chaves estrangeiras; barbeiro/serviço precisa existir e estar ativo (RN12) |
| 4. Exclusão | RN12 (`ON DELETE RESTRICT`, inativação); RN21 (bloqueio passado não é removido) |
| 5. Estados e status | RN10, RN22, RN38 (só agendado ou confirmado, até 2 h antes) |
| 6. Datas e valores | RN01, RN02, RN03, RN21, RN28, RN30; `CHECK` de preço e duração; RN29 usa o preço gravado no agendamento |
| 7. Validação no servidor | Todas as regras são validadas no backend, mesmo que o front também valide |
| 8. Mensagens ao usuário | Toda resposta de erro tem `{"erro": "mensagem clara"}`; o front mostra a mensagem |
| 9. Permissões | RN13, RN15, RN16, RN17, RN19, RN20, RN25–RN27, RN30, RN32, RN39, RN40 (o cliente só cancela o horário de quem tem o link ou o telefone + código); foto e relatório só pelo admin (RF15, RF17) |
| 10. Consistência | RN04 e RN14 |

## 7. Jornadas do usuário

**Jornada 1 — Cliente reserva um corte**
1. Abre o site (T01): fundo com o nome BAVARUS e o botão verde "Agende seu horário agora".
2. Clica no botão → o painel com as fotos dos barbeiros sobe na mesma tela. Escolhe o barbeiro (ou "Sem preferência") e clica em "Continuar" → a entrada vira uma faixa com o barbeiro escolhido e aparecem os serviços.
3. Marca "Corte" e "Barba" → o resumo mostra 70 min e o total.
4. Escolhe a data → o sistema mostra apenas os horários livres.
5. Escolhe 10:00, digita nome e WhatsApp e escolhe como vai pagar (ex.: Pix).
6. Clica em "Confirmar agendamento" → vê "Seu horário está reservado! O barbeiro vai confirmar pelo WhatsApp" (T02).
   - *Alternativa:* outra pessoa pegou o horário no mesmo instante → mensagem "horário acabou de ser ocupado" e a lista é recarregada.
   - *Erro:* telefone inválido → mensagem no resumo e foco no campo.
   - *Erro:* não escolheu a forma de pagamento → o botão "Confirmar agendamento" fica bloqueado (e o servidor recusa com 400).
   - *Alternativa:* escolheu "Sem preferência" → vê os horários de todos juntos; na reserva o sistema escolhe o barbeiro (RN23) e a tela T02 mostra quem vai atender.
   - *Alternativa:* quer outro barbeiro → "Trocar barbeiro" na faixa do topo reabre a escolha.
   - *Erro:* escolheu um domingo → aparece só o aviso "A BAVARUS Barbeiros não abre aos domingos. Atendemos de segunda a sábado: escolha outro dia."; os horários e o resumo não aparecem (RN37).

**Jornada 2 — Barbeiro confirma os clientes de amanhã (fim do expediente)**
1. Abre `/painel` (T03), entra com o próprio usuário.
2. Vê só a própria agenda (T04) e clica em "Amanhã".
3. Em cada cliente "Agendado", clica em "Confirmar e avisar no WhatsApp".
4. O status muda para Confirmado e o WhatsApp da BAVARUS abre na conversa do cliente com a mensagem pronta.
5. O barbeiro só aperta "enviar".
   - *Alternativa:* o navegador bloqueou a janela → o painel mostra o link "abrir o WhatsApp".
   - *Alternativa:* precisa mandar de novo → botão "Reenviar WhatsApp".
   - *Erro:* tenta confirmar agendamento de outro barbeiro (chamando a rota direto) → 403.
   - *Alternativa:* esqueceu o painel aberto → depois de 14 minutos sem uso aparece "Você ainda está aí?"; sem resposta em 1 minuto, o painel sai sozinho e volta para o login (RN26).
   - *Alternativa:* atualizou a página sem querer no celular → o painel continua aberto, sem pedir a senha (RN25).
   - *Alternativa:* fechou o navegador e abriu de novo 5 minutos depois → continua logado; abriu 20 minutos depois → precisa entrar de novo (RN25, RN26).
   - *Erro:* errou a senha 5 vezes seguidas → "este usuário foi bloqueado por 15 minutos"; depois desse tempo consegue entrar (RN32).

**Jornada 3 — Dono cadastra um barbeiro e bloqueia um feriado**
1. Entra no painel como administrador → aparece também o menu "Barbeiros".
2. Em T05, cadastra nome, usuário e senha inicial do novo barbeiro → ele já aparece para os clientes com o expediente padrão.
3. Ainda em T05, clica em "Enviar foto" no barbeiro novo → a foto aparece no site na bolinha acima do nome.
4. Em T06, escolhe "Barbearia inteira", a data do feriado e o horário → ninguém consegue agendar nesse período.
   - *Erro:* usuário já existe → "Já existe um barbeiro com esse usuário."
   - *Erro:* foto em formato errado ou maior que 2 MB → mensagem e nada é trocado.
   - *Erro:* já tem cliente agendado no período do bloqueio → mensagem pedindo para cancelar/remarcar antes.

**Jornada 4 — Dono vê quanto cada barbeiro fez no mês passado**
1. Entra no painel como administrador e abre a aba "Relatório" (T07).
2. Clica em "Mês passado" → as datas são preenchidas (ex.: 01/10 a 31/10) e o relatório aparece com a barbearia inteira.
3. No final, vê os totais: por serviço (Corte = 56, Barba = 85...), por forma de pagamento (Pix, Dinheiro, Cartões) e por barbeiro, com os valores.
4. Escolhe um barbeiro no filtro e clica em "Gerar relatório" → a lista e os totais passam a ser só dele.
5. Escolhe "Pix" em "Forma de pagamento" → vê só o que entrou por Pix.
6. Clica em "Imprimir / salvar PDF" para guardar.
   - *Erro:* data final antes da inicial → "A data final deve ser igual ou depois da data inicial."
   - *Erro:* período maior que 1 ano → mensagem pedindo um período menor.
   - *Alternativa:* nenhum atendimento no período → "Nenhum atendimento neste período" e totais zerados.
   - *Erro:* um barbeiro tenta abrir o relatório chamando a rota direto → 403.

**Jornada 5 — Cliente chega sem agendar e o barbeiro está livre (balcão)**
1. Um cliente entra na barbearia e pede corte e barba. O Diego está livre e atende na hora.
2. No painel, o Diego abre a aba "Atendimento no balcão" (T08). A data e a hora já vêm com o momento atual.
3. Digita o nome do cliente (o telefone é opcional), marca Corte e Barba (o total aparece: R$ 70,00), escolhe "Dinheiro" e clica em "Registrar atendimento".
4. O atendimento aparece na agenda como Concluído, com a etiqueta "Balcão", e entra no relatório do mês (bloco "Site x balcão").
   - *Erro:* outro cliente está agendado nesse horário → "Esse horário já está com João (14:00 às 15:10). Se esse cliente não veio, cancele o agendamento dele (com o motivo) e registre de novo." (RN34)
   - *Erro:* colocou um horário que ainda não chegou → "O atendimento de balcão é registrado depois que começa..." (RN33)
   - *Alternativa:* lançou errado → na agenda, "Cancelar lançamento" com o motivo; sai do relatório.
   - *Alternativa:* o dono registra para outro barbeiro → escolhe quem atendeu no campo "Barbeiro que atendeu".

**Jornada 6 — Barbeiro cancela um horário e avisa o cliente**
1. O barbeiro tem um imprevisto e precisa desmarcar o cliente das 15:00.
2. Na agenda (T04), clica em "Cancelar" → abre a janela pedindo o motivo.
3. Escreve "tive um imprevisto com o meu filho" e clica em "Cancelar e avisar no WhatsApp".
4. O horário fica Cancelado (o motivo aparece no card e o horário volta a ficar livre no site) e o WhatsApp da BAVARUS abre na conversa do cliente com a mensagem pronta; o barbeiro só aperta "enviar".
   - *Erro:* tenta cancelar sem escrever o motivo → "Escreva o motivo do cancelamento" (e o servidor recusa com 400).
   - *Alternativa:* o navegador bloqueou a janela → o painel mostra o link "abrir o WhatsApp"; o botão "Avisar cliente no WhatsApp" também fica no card.
   - *Alternativa:* o dono inativa um barbeiro com 3 horários marcados → o painel avisa antes ("3 horários serão cancelados"), cancela os 3 com o motivo "Inatividade do barbeiro" e mostra a lista dos clientes, cada um com o botão do WhatsApp (RN36).

**Jornada 7 — Cliente cancela de casa, dias antes (sem login)**
1. O João agendou um corte para sexta às 14:00. Na tela de confirmação apareceu "SEU CÓDIGO: 4K7P", com o aviso para guardar.
2. Na quinta à noite, o barbeiro confirma e a mensagem do WhatsApp chega com o link de cancelamento e o código.
3. Na quarta, o João tem um imprevisto. Abre o site no mesmo celular e toca em "Meus agendamentos" no topo.
4. O horário de sexta já aparece (o celular lembrou). Ele toca em "Cancelar agendamento", escolhe (se quiser) "Tive um imprevisto" e toca em "Sim, cancelar".
5. Aparece "Agendamento cancelado. O horário já está livre para outra pessoa." No painel, o barbeiro vê o horário como "Cancelado · Pelo cliente" e não precisa avisar ninguém.
   - *Alternativa:* tocou no link da mensagem do WhatsApp → abre a mesma tela já com o horário dele (RN39).
   - *Alternativa:* está no computador do trabalho → em "Agendou em outro celular?", digita o telefone e o código 4K7P → os horários aparecem e ele cancela (RN40).
   - *Erro:* errou o código → "Telefone ou código não conferem... Restam 4 tentativas."; na 5ª vez errada a busca por esse telefone fica bloqueada por 15 minutos (RN40).
   - *Alternativa:* faltam 90 minutos para o horário → a tela mostra que o cancelamento precisa ser feito com a barbearia e o botão "Falar com a barbearia no WhatsApp" com a mensagem pronta (RN38).
   - *Alternativa:* a barbearia já tinha cancelado → o cartão mostra "Este horário foi cancelado pela barbearia" e o botão "Agendar outro horário".

## 8. Fluxogramas

**Fluxo 1 — Criar agendamento (servidor)**

```mermaid
flowchart TD
    A[POST /api/agendamentos] --> B{Dados válidos?<br/>nome, telefone, data, horário, serviços}
    B -- não --> E1[400 + mensagem]
    B -- sim --> C{Data no futuro e até 30 dias?}
    C -- não --> E2[422 + mensagem]
    C -- sim --> S{Serviços ativos?}
    S -- não --> E3[404 + mensagem]
    S -- sim --> P{Barbeiro escolhido<br/>ou Sem preferência?}
    P -- barbeiro --> D[Trava o barbeiro FOR UPDATE]
    D --> F{Barbeiro ativo?}
    F -- não --> E3
    F -- sim --> G{Cabe no expediente?}
    G -- não --> E4[422 fora do expediente]
    G -- sim --> H{Conflito com bloqueio ou outro agendamento?}
    H -- sim --> E5[409 horário ocupado]
    H -- não --> I{Cliente já tem agendamento ativo no dia?}
    P -- sem preferência --> Q[Trava todos os barbeiros ativos FOR UPDATE]
    Q --> T{Algum livre no horário?<br/>expediente, agenda e bloqueios}
    T -- não --> E7[409 nenhum barbeiro livre]
    T -- sim --> U[RN23: o livre com menos<br/>atendimentos no dia]
    U --> I
    I -- sim --> E6[422 RN09]
    I -- não --> J[Grava cliente, agendamento e serviços]
    J --> K[COMMIT → 201 reserva realizada]
    J -. erro .-> R[ROLLBACK → 500 mensagem genérica]
```

**Fluxo 2 — Confirmar atendimento e avisar no WhatsApp**

```mermaid
flowchart TD
    A[Barbeiro clica em Confirmar] --> B{Está logado e ativo?}
    B -- não --> E1[401 volta para o login]
    B -- sim --> C{Agendamento existe?}
    C -- não --> E2[404]
    C -- sim --> D{É da agenda dele<br/>ou é o admin?}
    D -- não --> E3[403 só a própria agenda]
    D -- sim --> F{AGENDADO → CONFIRMADO<br/>é permitido? RN10}
    F -- não --> E4[422 + mensagem]
    F -- sim --> G[UPDATE status + COMMIT]
    G --> H[Monta mensagem: nome, data, horário, serviços, barbeiro]
    H --> I[Abre wa.me/55 + telefone com o texto]
    I --> J[Barbeiro aperta Enviar no WhatsApp]
```

## 9. Telas previstas (desenhar no Miro)

| Código | Tela | Quem acessa | Campos | Ações e navegação |
|---|---|---|---|---|
| T01 | Agendamento (`/`) | Todos | **Entrada:** fundo com o nome BAVARUS, botão verde "Agende seu horário agora". **Escolha do barbeiro:** cartões com foto (ou iniciais) e nome, mais "Sem preferência"; etapas 1·Barbeiro, 2·Serviço, 3·Horário. **Depois:** faixa do barbeiro escolhido, cards de serviços, data, horários, nome, telefone, resumo | Botão verde → abre a escolha na mesma tela; "Voltar"; "Continuar" (só depois de escolher) → libera os serviços; "Trocar barbeiro"; cada etapa libera a próxima; "Confirmar agendamento" → T02 |
| T02 | Reserva realizada (mesma página) | Todos | Barbeiro que vai atender (com foto na faixa do topo), data, horário, serviços, total, aviso de confirmação pelo WhatsApp; **código para cancelar em destaque** com o aviso para guardar (RN40) | "Agendar outro horário" reabre a escolha do barbeiro; "Copiar código"; "Adicionar à minha agenda" (Google Agenda ou, no iPhone, Calendário com o link); "Mandar pro meu WhatsApp" (resumo + link na conversa "Você") |
| T09 | Meus agendamentos (`/meus-agendamentos` e `/cancelar/<token>`, janela por cima do site) | Cliente, sem login | Horários que ainda não passaram (data, hora, barbeiro, serviços, total, código, situação); "Agendou em outro celular?" com telefone e código | "Cancelar agendamento" → confirmação com motivo opcional → "Sim, cancelar"; perto do horário: "Falar com a barbearia no WhatsApp"; cancelado: "Agendar outro horário" (RF21, RN38–RN40) |
| T03 | Login do painel (`/painel`) | Barbeiro, admin | Usuário, senha; aviso "Você ainda está aí?" (inatividade) | "Entrar" → T04; o painel sempre abre nesta tela; no aviso: "Continuar conectado" ou "Sair agora" |
| T04 | Agenda (`/painel`, aba Agenda) | Barbeiro (a própria), admin (todas) | Atalhos Hoje / Amanhã / Esta semana / Este mês / Mês que vem, data, filtro de barbeiro (admin), período mostrado, cards de resumo, lista de atendimentos separada por dia, forma de pagamento de cada um | "Confirmar e avisar no WhatsApp", "Concluir", "Cancelar", "Reenviar WhatsApp", trocar a forma de pagamento; "Sair" → T03 |
| T05 | Barbeiros (aba Barbeiros) | Só admin | Nome, usuário, senha inicial; lista da equipe com a foto | "Cadastrar", "Enviar/Trocar foto", "Remover foto", "Inativar", "Reativar" |
| T07 | Relatório (aba Relatório) | Só admin | Atalhos Hoje / Esta semana / Este mês / Mês passado, datas De e Até, barbeiro (ou barbearia inteira), forma de pagamento; resumo (atendimentos, faturamento, cancelados), tabela de atendimentos (com a origem Site/Balcão e o motivo dos cancelados), totais por serviço, por pagamento, site x balcão e por barbeiro | "Gerar relatório", "Imprimir / salvar PDF" |
| T08 | Atendimento no balcão (aba Atendimento no balcão) | Barbeiro (a própria agenda), admin (escolhe o barbeiro) | Barbeiro que atendeu (admin), nome do cliente, telefone (opcional), data, hora em que começou, serviços feitos (com o total), forma de pagamento | "Registrar atendimento" → aparece na agenda como Concluído / Balcão |
| — | Janelas do painel | Barbeiro, admin | **Cancelar:** motivo do cancelamento. **Inativar barbeiro:** quantos horários serão cancelados. **Avisar clientes:** lista dos cancelados com o botão do WhatsApp | "Cancelar e avisar no WhatsApp", "Voltar"; "Inativar e cancelar os horários"; "Avisar no WhatsApp", "Fechar" |
| T06 | Bloqueios (aba Bloqueios) | Barbeiro (a própria), admin (todas) | Agenda (admin), data, início, fim, motivo; lista de bloqueios | "Bloquear", "Remover" |

## 10. Banco de dados

8 tabelas, todas relacionadas (script em `database/schema.sql`):

```mermaid
erDiagram
    barbeiros ||--o{ horarios_trabalho : "trabalha em"
    barbeiros ||--o{ sessoes : "está logado em"
    barbeiros ||--o{ bloqueios_agenda : "tem"
    barbeiros ||--o{ agendamentos : "atende"
    clientes  ||--o{ agendamentos : "faz"
    agendamentos ||--|{ agendamento_servicos : "contém"
    servicos  ||--o{ agendamento_servicos : "aparece em"

    barbeiros {
        int id PK
        varchar nome UK
        varchar usuario UK
        varchar senha_hash
        enum perfil "BARBEIRO ou ADMIN"
        varchar foto "arquivo em uploads/barbeiros, nulo = sem foto"
        tinyint ativo
        tinyint tentativas_login "senhas erradas seguidas (RN32)"
        datetime bloqueado_ate "nulo = pode entrar"
    }
    sessoes {
        int id PK
        int barbeiro_id FK
        char token_hash UK "SHA-256 do token"
        datetime criada_em
        datetime ultimo_uso
    }
    servicos {
        int id PK
        varchar nome UK
        int preco_centavos
        smallint duracao_minutos
        tinyint ativo
    }
    clientes {
        int id PK
        varchar nome
        varchar telefone UK "nulo só no balcão (RN33)"
        tinyint tentativas_codigo "RN40"
        datetime codigo_bloqueado_ate "RN40"
    }
    horarios_trabalho {
        int id PK
        int barbeiro_id FK
        tinyint dia_semana
        time hora_inicio
        time hora_fim
    }
    bloqueios_agenda {
        int id PK
        int barbeiro_id FK "nulo = barbearia toda"
        datetime inicio
        datetime fim
        varchar motivo
    }
    agendamentos {
        int id PK
        int cliente_id FK
        int barbeiro_id FK
        datetime inicio
        datetime fim
        enum status
        enum forma_pagamento "PIX, DINHEIRO, DEBITO, CREDITO; nulo = antes da v5"
        enum origem "SITE ou BALCAO (RF19)"
        varchar motivo_cancelamento "obrigatório ao cancelar (RN35)"
        varchar token_cancelamento UK "link secreto (RN39)"
        char codigo_cliente "código curto (RN40)"
        enum cancelado_por "BARBEARIA ou CLIENTE"
        datetime cancelado_em
    }
    agendamento_servicos {
        int agendamento_id PK,FK
        int servico_id PK,FK
        int preco_centavos
        smallint duracao_minutos
    }
```

**Por que existe a tabela `sessoes`:** com ela o servidor sabe quem está logado e consegue encerrar um login na hora (botão Sair, 15 minutos sem uso, 8 horas, barbeiro inativado). Cada aparelho tem a própria linha, então sair no celular não derruba o computador da barbearia. A linha é apagada quando a sessão acaba.

**Por que a forma de pagamento fica em `agendamentos`:** cada atendimento é pago de um jeito só, então é uma coluna do próprio agendamento (e não uma tabela nova). O relatório soma por essa coluna. Os atendimentos de antes da versão 5 ficam com `NULL` e aparecem como "Não informado".

**Por que o relatório não tem tabela própria:** ele é calculado na hora a partir de `agendamentos` e `agendamento_servicos` (que guardam o preço do momento — RN11). Assim não existe número "guardado" que possa ficar diferente da agenda. O índice `idx_agendamentos_inicio` deixa a busca por período rápida.

**Por que o login fica na tabela `barbeiros`:** todo usuário do painel é um barbeiro (o dono também atende). Assim o "barbeiro logado" e o "barbeiro do agendamento" são o mesmo `id`, e a regra "só a própria agenda" vira uma comparação simples.

## 11. Validações

| Dado | Aceita | Rejeita |
|---|---|---|
| Nome | 3–100 letras e espaços | vazio, números, símbolos |
| Telefone | 10 ou 11 dígitos com DDD (máscara é removida) | DDD com 0, celular sem 9, tamanho errado |
| Data | hoje até +30 dias, formato AAAA-MM-DD | data passada, além do limite, formato errado |
| Horário | HH:MM, no futuro, dentro do expediente e livre | horário passado, fora do expediente, ocupado ou bloqueado |
| Dia escolhido pelo cliente | dia em que a barbearia (e o barbeiro escolhido) atende | dia fechado (ex.: domingo): só o aviso aparece, sem horários e sem resumo (RN37) |
| Serviços | 1 a 4 IDs diferentes de serviços ativos | lista vazia, repetidos, inativos, mais de 4 |
| Status | somente as transições da RN10 | qualquer outra |
| Usuário | 3–30: letras sem acento, números, ponto, _ (vira minúsculo) | vazio, acento, espaço, já existente |
| Senha | 8–72 caracteres com letra e número | curta, só letras, só números |
| Barbeiro (cliente) | id de barbeiro ativo ou `qualquer` (Sem preferência) | id zero/negativo, texto, barbeiro inativo |
| Foto | JPG, PNG ou WEBP até 2 MB (conferido pelos bytes) | GIF, PDF, texto renomeado para .jpg, arquivo vazio, maior que 2 MB |
| Login | usuário e senha preenchidos; até 4 senhas erradas seguidas | 5ª senha errada seguida → usuário bloqueado por 15 min (RN32) |
| Token da sessão | cabeçalho `Authorization: Bearer <token>` de uma sessão existente, dentro dos prazos | sem cabeçalho, outro tipo (ex.: Basic), token inventado, encerrado ou expirado |
| Forma de pagamento | PIX, DINHEIRO, DEBITO, CREDITO (maiúsculo ou minúsculo) | vazio, outra forma (boleto, cheque) |
| Período (agenda) | `periodo` = hoje, amanha, semana, mes, proximo_mes; ou um dia; ou de/até com até 62 dias | período desconhecido, data final antes da inicial, mais de 62 dias |
| Período (relatório) | atalhos ou de/até com até 366 dias; barbeiro existente (ativo ou inativo); forma de pagamento válida ou "Não informado" | data final antes da inicial, mais de 1 ano, barbeiro inexistente, forma inválida |
| Bloqueio | fim depois do início, no futuro, até 30 dias, motivo 3–150 | período invertido, passado, sobre cliente agendado |
| Atendimento de balcão | nome, 1 a 4 serviços, forma de pagamento; telefone opcional (se vier, RN07); início que já passou, até 30 dias atrás; barbeiro ativo (admin escolhe, barbeiro só o próprio) | horário no futuro, mais de 30 dias atrás, por cima de outro atendimento, sem forma de pagamento, agenda de outro barbeiro (403) |
| Motivo do cancelamento | 3–150 caracteres | vazio ou só espaços, mais de 150 |

## 12. Situações de erro

| Situação | Resposta do sistema |
|---|---|
| Banco fora do ar | 503 "Não foi possível acessar o banco de dados. Tente novamente." |
| Horário ocupado no momento da reserva | 409; o front recarrega os horários livres |
| Barbeiro/serviço inativado enquanto o cliente agendava | 404 com mensagem; nada é gravado |
| Erro inesperado no meio da gravação | Rollback (nada é gravado) e 500 com mensagem genérica; detalhe técnico só no log |
| Usuário ou senha errados | 401 "Usuário ou senha incorretos." (mesma mensagem nos dois casos) |
| 5 senhas erradas seguidas | 429 "Senha errada 5 vezes seguidas... bloqueado por 15 minutos"; durante o bloqueio, 429 com os minutos que faltam (RN32) |
| Sem login / sessão encerrada / barbeiro inativado | 401; o painel apaga os dados da tela e volta para o login |
| 15 minutos sem uso | Aviso 1 minuto antes; depois 401 "Você ficou um tempo sem usar o painel e saiu por segurança." |
| 8 horas depois do login | 401 "Sua sessão chegou ao limite de tempo. Entre novamente." |
| Perfil sem permissão (ex.: barbeiro cadastrando barbeiro) | 403 com mensagem |
| "Sem preferência" e todos os barbeiros ocupados no horário | 409 "Nenhum barbeiro está livre nesse horário. Escolha outro." |
| Foto inválida ou grande demais | 415 / 413 com mensagem; a foto atual continua |
| Erro ao gravar a foto no banco | O arquivo novo é apagado e a foto antiga continua (banco e pasta iguais) |
| Agendar sem forma de pagamento | 400 "Escolha a forma de pagamento." (a tela já não deixa confirmar) |
| Barbeiro abre o relatório | 403 "Apenas o administrador pode fazer isso." (a aba nem aparece para ele) |
| Período do relatório ou da agenda inválido | 400 / 422 com a mensagem do problema |
| Trocar o pagamento de atendimento cancelado | 422 com mensagem |
| Navegador bloqueia a janela do WhatsApp | O status é confirmado (ou cancelado) e o painel mostra o link "abrir o WhatsApp" |
| Cancelar sem motivo | 400 "Informe o motivo do cancelamento (3 a 150 caracteres)." |
| Balcão por cima de outro atendimento | 409 "Esse horário já está com (cliente)... cancele o agendamento dele e registre de novo." |
| Balcão com horário no futuro | 422 "O atendimento de balcão é registrado depois que começa..." |
| Cliente do balcão sem telefone | O cancelamento funciona, mas não há aviso pelo WhatsApp (a janela avisa antes) |
| Link de cancelamento incompleto ou inventado | 404 "Agendamento não encontrado. Confira se o link está completo." |
| Cliente cancela com menos de 2 h | 422 "Faltam menos de 2 horas... precisa ser feito com a barbearia" + botão do WhatsApp da barbearia |
| Cliente cancela de novo um horário já cancelado | 422 "Você cancelou este horário." |
| Telefone ou código errado em "Meus agendamentos" | 404 com quantas tentativas restam; na 5ª: 429 e bloqueio de 15 min para aquele telefone |
| Aba anônima (sem localStorage) | "Meus agendamentos" não lembra sozinho; o telefone + código e o link continuam funcionando |
| Painel parado por mais de 15 minutos e o navegador reaberto | Volta ao login com "Você ficou um tempo sem usar o painel..." (o servidor também recusa o token) |

## 13. Escopo

**A aplicação TERÁ nesta versão:** RF01 a RF21.

**A aplicação NÃO TERÁ nesta versão:**
- Pagamento online (o pagamento é feito na barbearia; o cliente só informa a forma).
- Exportar o relatório para planilha (Excel/CSV): o relatório pode ser impresso ou salvo em PDF.
- Gráficos no relatório (os totais são mostrados em números).
- Remarcação direta pelo cliente (ele cancela em "Meus agendamentos" e agenda outro horário pelo botão "Agendar outro horário").
- Botões dentro da mensagem do WhatsApp (só existem na API paga da Meta): o cancelamento vai como link na mensagem.
- Editar um atendimento de balcão já registrado (se lançou errado, cancela com motivo e registra de novo).
- Login de clientes ou histórico do cliente.
- Envio automático de WhatsApp (API da Meta/Twilio): a mensagem é aberta pronta e o barbeiro envia, sem custo e sem depender de aprovação de modelos.
- Lembrete automático para o cliente.
- Tela para mudar o expediente semanal: todo barbeiro entra com o expediente padrão (segunda a sábado, 9h–12h e 13h30–19h); folgas e exceções são feitas por bloqueio.
- Tela de cadastro de serviços e preços (feito no banco, `database/seed.sql`).
- Troca e recuperação de senha pela tela.
- Mais de um administrador.
- Recorte da foto pela tela (a foto é mostrada em círculo, centralizada no rosto; envie uma foto já mais ou menos quadrada).

## 14. Tecnologias

| Área | Escolha |
|---|---|
| Backend | Python 3 + Flask (Blueprints) |
| Banco | MySQL/MariaDB com `mysql-connector-python` |
| Front-end | HTML, CSS e JavaScript puro (`fetch`) |
| Login | Token aleatório (`secrets`) guardado no navegador (localStorage), hash SHA-256 na tabela `sessoes`, expira com 15 min sem uso + hash de senha com `werkzeug.security` |
| Cancelamento pelo cliente | Token aleatório (`secrets`) por agendamento + código curto de 4 caracteres; localStorage para "lembrar" no mesmo celular |
| WhatsApp | Link `wa.me` (click-to-chat), sem API |
| Configuração | `python-dotenv` (.env) |
| Testes | pytest |
| Versionamento | Git + GitHub |
| Publicação | AlwaysData (Python WSGI + MySQL) |

## 15. Uso de IA no planejamento

Usei a IA (Claude) como apoio em todas as etapas, e as decisões sobre o sistema foram minhas. O registro completo, com o que pedi, o que a IA sugeriu, o que eu decidi e como testei, está em `docs/registro-uso-ia.md`.

**Onde a IA ajudou:**
- Organizar o planejamento seguindo o enunciado: requisitos, regras de negócio, jornadas, fluxogramas, telas e o modelo do banco.
- Revisar a estrutura do código (separar rotas, regras e banco) e escrever os testes automáticos.
- Sugerir como implementar as ideias que eu trouxe: os perfis de acesso, a confirmação pelo WhatsApp, a nova tela de entrada, a segurança do painel, o relatório e a forma de pagamento.

**O que eu decidi depois de analisar as sugestões:**
- **Perfis:** cliente sem login, barbeiro vendo só a própria agenda, e o dono como único administrador, que cadastra os barbeiros.
- **WhatsApp:** descartei o envio automático pela API (Twilio/Meta), que tinha custo e dependia de aprovação. O barbeiro confirma no fim do expediente e o WhatsApp da barbearia abre com a mensagem pronta.
- **Tela de entrada:** depois do comentário do professor, a ideia foi minha: o nome da barbearia no fundo e um botão verde grande que já mostra os barbeiros.
- **Segurança do painel:** percebi testando que o painel abria sem pedir senha e pedi para corrigir. Também escolhi bloquear o login depois de 5 senhas erradas.
- **Ajustes finais pedidos pelo professor:** a agenda da semana e do mês, o relatório do dono e a forma de pagamento, para saber em qual forma a barbearia mais recebe.
- **Publicação:** um site só na AlwaysData, com o painel em `/painel`.
- **Fora desta versão:** pagamento online, login de cliente e envio automático de mensagens (seção 13).

**Como validei:** rodei os testes automáticos (`python -m pytest`), testei os cenários no banco MariaDB e usei o sistema no navegador, no computador e no celular.
