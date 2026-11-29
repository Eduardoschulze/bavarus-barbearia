# Checklist de entrega (seção 14 do enunciado) — prazo 03/12/2026

| Item | Situação neste projeto |
|---|---|
| Miro completo e atualizado | ✅ Quadro atualizado em 29/11/2026 com as versões 1 a 5: notas amarelas reescritas para a versão atual (RF01–RF18, RN01–RN32, perfis, escopo, erros, Uso de IA) e notas verdes com o histórico das versões 2 a 5. Link público só para visualização: https://miro.com/app/board/uXjVH0Nhr3Q=/ |
| Planejamento apresentado e aprovado | ⬜ Apresentação 1 |
| Pelo menos 8 requisitos funcionais | ✅ RF01–RF18 |
| Pelo menos 10 regras de negócio específicas | ✅ RN01–RN32, implementadas e testadas |
| Perfis de acesso com permissões bloqueadas no servidor | ✅ Cliente, barbeiro e administrador (`services/permissoes.py`); sessão encerrada ao sair da página e após 15 min sem uso (`services/sessoes.py`); 5 senhas erradas bloqueiam por 15 min (RN32) |
| Pelo menos 4 tabelas, 3 relacionadas | ✅ 8 tabelas, 7 relacionamentos (`database/schema.sql`) |
| Jornadas e fluxos documentados | ✅ 3 jornadas e 2 fluxogramas no planejamento |
| Telas desenhadas e identificadas | ✅ Protótipo das telas no Miro + prints do sistema pronto (T01 Agendamento, T04 Painel do administrador, T07 Relatório) |
| Python + MySQL/MariaDB | ✅ Flask + MySQL |
| Regras implementadas e testadas | ✅ `python -m pytest` (106 testes) |
| Sei explicar todas as funções | ⬜ Revisar `services/` e `routes/` com o planejamento aberto |
| Sei explicar o que a aplicação não faz | ✅ Seção 13 do planejamento |
| Todos os arquivos-fonte no GitHub | ✅ https://github.com/Eduardoschulze/bavarus-barbearia (repositório novo, separado do `barbearia`) |
| Commits mostram a evolução | ⬜ Fazer commits pequenos, um por mudança |
| Nenhuma senha/chave no GitHub | ⬜ Conferir que o `.env` não foi adicionado; trocar as chaves que já vazaram no repositório antigo |
| Uso de IA registrado | ✅ `docs/registro-uso-ia.md` (linhas 1–6) e seção 15 do planejamento — revisar antes da apresentação |
| Homologada antes da publicação | ⬜ Apresentação 2 |
| Publicada e funcionando na AlwaysData | ⬜ `docs/publicacao-alwaysdata.md` |
| README e versão final no GitHub | ⬜ Colocar os links no README |
| Links do Miro, GitHub e AlwaysData entregues | ⬜ |
