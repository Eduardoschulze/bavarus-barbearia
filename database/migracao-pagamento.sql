-- ==========================================================
-- Atualização para quem já tem o banco da versão 4
-- (quem cria o banco do zero com schema.sql NÃO precisa rodar)
-- RF18 / RN31 - forma de pagamento escolhida no agendamento
-- RF16 / RF17 - índice por data para a agenda do período e o relatório
--
-- Os agendamentos que já existem ficam com forma_pagamento NULL e
-- aparecem como "Não informado" na agenda e no relatório.
-- ==========================================================

ALTER TABLE agendamentos
    ADD COLUMN forma_pagamento ENUM('PIX', 'DINHEIRO', 'DEBITO', 'CREDITO') NULL
    AFTER status;

CREATE INDEX idx_agendamentos_inicio ON agendamentos (inicio);
