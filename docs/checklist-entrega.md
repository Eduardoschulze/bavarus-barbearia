# Checklist de entrega (seção 14 do enunciado) — prazo 03/12/2026

| Item | Situação neste projeto |
|---|---|
| Miro completo e atualizado | ✅ Quadro atualizado em 29/11/2026 com as versões 1 a 6: notas amarelas reescritas para a versão atual (RF01–RF20, RN01–RN37, perfis, escopo, erros, Uso de IA) e notas verdes com o histórico das versões 2 a 6. Link público só para visualização: https://miro.com/app/board/uXjVH0Nhr3Q=/ |
| Planejamento apresentado e aprovado | ✅ Apresentação 1 (Miro aprovado) |
| Pelo menos 8 requisitos funcionais | ✅ RF01–RF20 |
| Pelo menos 10 regras de negócio específicas | ✅ RN01–RN37, implementadas e testadas |
| Perfis de acesso com permissões bloqueadas no servidor | ✅ Cliente, barbeiro e administrador (`services/permissoes.py`); sessão encerrada ao sair da página e após 15 min sem uso (`services/sessoes.py`); 5 senhas erradas bloqueiam por 15 min (RN32) |
| Pelo menos 4 tabelas, 3 relacionadas | ✅ 8 tabelas, 7 relacionamentos (`database/schema.sql`) |
| Jornadas e fluxos documentados | ✅ 3 jornadas e 2 fluxogramas no planejamento |
| Telas desenhadas e identificadas | ✅ Protótipo das telas no Miro + prints do sistema pronto (T01 Agendamento, T04 Painel do administrador, T07 Relatório, T08 Atendimento no balcão) |
| Python + MySQL/MariaDB | ✅ Flask + MySQL |
| Regras implementadas e testadas | ✅ `python -m pytest` (134 testes) + cenários das versões 6 e 7 no MariaDB e no navegador |
| Sei explicar todas as funções | ⬜ Revisar `services/` e `routes/` com o planejamento aberto |
| Sei explicar o que a aplicação não faz | ✅ Seção 13 do planejamento |
| Todos os arquivos-fonte no GitHub | ✅ https://github.com/Eduardoschulze/bavarus-barbearia (repositório novo, separado do `barbearia`) |
| Commits mostram a evolução | ✅ Commits em etapas no repositório novo (estrutura → banco → regras → rotas → telas → documentação → ajustes) |
| Nenhuma senha/chave no GitHub | ✅ Só o `.env.example` (sem valores) está no repositório; o `.env` nunca foi enviado. Recomendado: trocar as chaves que vazaram no repositório antigo `barbearia` |
| Uso de IA registrado | ✅ `docs/registro-uso-ia.md` (linhas 1–9, com a Decisão do aluno) e seção 15 do planejamento |
| Homologada antes da publicação | ✅ Apresentação 2 em 26/11/2026; ajustes pedidos pelo professor feitos na versão 5. Versão 6 (29/11/2026): atendimento de balcão, cancelamento com motivo e aviso no WhatsApp, inativar barbeiro cancela os horários dele. Versão 7 (30/11/2026): o cliente cancela sozinho em "Meus agendamentos" (link, ou telefone + código), e o painel não pede a senha ao atualizar (sai com 15 min sem uso) |
| Publicada e funcionando na AlwaysData | ✅ Publicada em 29/11/2026: https://eduardoschulze.alwaysdata.net (banco `eduardoschulze_bavarus`, site Python WSGI). Testado: `/api/health` ok, barbeiros, serviços e horários vindos do banco, `/painel` e `/admin` abrem o login, rotas do painel sem login → 401 |
| README e versão final no GitHub | ✅ README com os links do Miro, do GitHub e da AlwaysData |
| Links do Miro, GitHub e AlwaysData entregues | ⬜ Entregar ao professor: Miro https://miro.com/app/board/uXjVH0Nhr3Q=/ · GitHub https://github.com/Eduardoschulze/bavarus-barbearia · Site https://eduardoschulze.alwaysdata.net |
