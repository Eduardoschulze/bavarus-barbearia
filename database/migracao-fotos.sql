-- ==========================================================
-- Atualização para quem já tem o banco da versão 2
-- (quem cria o banco do zero com schema.sql NÃO precisa rodar)
-- RF15 - foto do barbeiro
-- ==========================================================

ALTER TABLE barbeiros
    ADD COLUMN foto VARCHAR(120) NULL AFTER perfil;
