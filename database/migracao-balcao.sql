-- ==========================================================
-- Versão 6: atendimento de balcão e motivo do cancelamento
--   RF19 / RN33 / RN34 - atendimento de quem chegou sem agendar
--   RF20 / RN35 / RN36 - cancelar com motivo e avisar o cliente
--
-- Rode só em um banco que já existia (versão 5). Banco novo usa o
-- schema.sql, que já tem estas colunas. O configurar_banco.py
-- descobre sozinho se precisa rodar este arquivo.
-- ==========================================================

-- No balcão o telefone do cliente é opcional (só o nome é obrigatório).
-- O UNIQUE continua valendo: telefones repetidos não entram, e vários
-- clientes sem telefone (NULL) podem existir.
ALTER TABLE clientes
    MODIFY telefone VARCHAR(11) NULL;

ALTER TABLE agendamentos
    ADD COLUMN origem ENUM('SITE', 'BALCAO') NOT NULL DEFAULT 'SITE' AFTER forma_pagamento,
    ADD COLUMN motivo_cancelamento VARCHAR(150) NULL AFTER origem;
