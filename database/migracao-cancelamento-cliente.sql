-- ==========================================================
-- Versão 7: o cliente cancela o próprio horário, sem login
--   RF21 / RN38 / RN39 / RN40
--
-- Rode só em um banco que já existia (versão 6). Banco novo usa o
-- schema.sql, que já tem estas colunas. O configurar_banco.py
-- descobre sozinho se precisa rodar este arquivo e, depois, cria o
-- link e o código dos horários que já estavam marcados.
-- ==========================================================

ALTER TABLE agendamentos
    ADD COLUMN token_cancelamento VARCHAR(64) NULL AFTER motivo_cancelamento,
    ADD COLUMN codigo_cliente CHAR(4) NULL AFTER token_cancelamento,
    ADD COLUMN cancelado_por ENUM('BARBEARIA', 'CLIENTE') NULL AFTER codigo_cliente,
    ADD COLUMN cancelado_em DATETIME NULL AFTER cancelado_por,
    ADD CONSTRAINT uq_agendamentos_token UNIQUE (token_cancelamento);

-- Cancelamentos feitos antes desta versão foram todos pela barbearia
UPDATE agendamentos SET cancelado_por = 'BARBEARIA' WHERE status = 'CANCELADO';

ALTER TABLE clientes
    ADD COLUMN tentativas_codigo TINYINT UNSIGNED NOT NULL DEFAULT 0 AFTER telefone,
    ADD COLUMN codigo_bloqueado_ate DATETIME NULL AFTER tentativas_codigo;
