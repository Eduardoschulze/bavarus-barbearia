-- ==========================================================
-- Atualização para quem já tem o banco da versão 4
-- (rode depois do migracao-pagamento.sql)
-- (quem cria o banco do zero com schema.sql NÃO precisa rodar)
-- RN32 - limite de tentativas de login:
--   5 senhas erradas seguidas -> usuário bloqueado por 15 minutos
-- ==========================================================

ALTER TABLE barbeiros
    ADD COLUMN tentativas_login TINYINT UNSIGNED NOT NULL DEFAULT 0 AFTER ativo,
    ADD COLUMN bloqueado_ate    DATETIME NULL AFTER tentativas_login;
