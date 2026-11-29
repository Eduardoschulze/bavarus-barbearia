-- ==========================================================
-- Atualização para quem já tem o banco da versão 3
-- (quem cria o banco do zero com schema.sql NÃO precisa rodar)
-- RN25 e RN26 - sessões do painel guardadas no servidor
-- ==========================================================

CREATE TABLE IF NOT EXISTS sessoes (
    id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    barbeiro_id  INT UNSIGNED NOT NULL,
    token_hash   CHAR(64)     NOT NULL,
    criada_em    DATETIME     NOT NULL,
    ultimo_uso   DATETIME     NOT NULL,
    CONSTRAINT uq_sessoes_token UNIQUE (token_hash),
    CONSTRAINT fk_sessoes_barbeiro FOREIGN KEY (barbeiro_id)
        REFERENCES barbeiros (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
