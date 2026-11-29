-- ==========================================================
-- Dados iniciais: catálogo de serviços.
-- Ajuste nomes, preços e durações para os valores reais.
--
-- Os barbeiros NÃO são criados aqui, porque cada um tem login
-- e senha. Depois de rodar este arquivo:
--   1. python criar_admin.py   -> cria o dono (perfil ADMIN)
--   2. o dono entra em /painel e cadastra os outros barbeiros
-- ==========================================================

SET NAMES utf8mb4;

INSERT INTO servicos (nome, preco_centavos, duracao_minutos) VALUES
    ('Corte',            4000, 40),
    ('Barba',            3000, 30),
    ('Sobrancelha',      1500, 10),
    ('Pigmentação',      2500, 20);
