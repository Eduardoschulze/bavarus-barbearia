-- ==========================================================
-- A BAVARUS atende de segunda a sábado (antes o padrão era
-- terça a sábado). Copia o expediente de terça para segunda
-- de cada barbeiro que ainda não tem segunda-feira.
--
-- Pode rodar mais de uma vez: quem já tem segunda não é mexido.
-- O configurar_banco.py descobre sozinho se precisa rodar.
-- dia_semana: 1 = segunda, 2 = terça ... 7 = domingo
-- ==========================================================

INSERT INTO horarios_trabalho (barbeiro_id, dia_semana, hora_inicio, hora_fim, ativo)
SELECT t.barbeiro_id, 1, t.hora_inicio, t.hora_fim, t.ativo
FROM horarios_trabalho t
WHERE t.dia_semana = 2
  AND NOT EXISTS (
      SELECT 1 FROM horarios_trabalho s
      WHERE s.barbeiro_id = t.barbeiro_id AND s.dia_semana = 1
  );
