-- ============================================================
-- Script 03: Funções e Procedimentos Armazenados
-- Conceito: encapsulamento de lógica de negócio no banco de dados,
-- reutilização e performance (evita múltiplos round-trips)
-- ============================================================


-- ============================================================
-- FUNÇÕES PARA DASHBOARD DE ESCUDERIA
-- ============================================================

-- Função: quantidade de vitórias de uma escuderia
-- Vitória = posição '1' na tabela RESULTS
CREATE OR REPLACE FUNCTION fn_constructor_victories(p_constructor_id INT)
RETURNS INT AS $$
    -- Conceito: consulta com filtro e agregação
    SELECT COUNT(*)::INT
      FROM results
     WHERE constructor_id = p_constructor_id
       AND position = '1';
$$ LANGUAGE SQL STABLE;


-- Função: quantidade de pilotos diferentes que já correram pela escuderia
CREATE OR REPLACE FUNCTION fn_constructor_pilot_count(p_constructor_id INT)
RETURNS INT AS $$
    -- Conceito: agregação com COUNT DISTINCT
    SELECT COUNT(DISTINCT driver_id)::INT
      FROM results
     WHERE constructor_id = p_constructor_id;
$$ LANGUAGE SQL STABLE;


-- Função: primeiro e último ano da escuderia em RESULTS
CREATE OR REPLACE FUNCTION fn_constructor_years(p_constructor_id INT)
RETURNS TABLE(primeiro_ano INT, ultimo_ano INT) AS $$
    -- Conceito: consulta com junções e agregação MIN/MAX
    SELECT MIN(s.year)::INT,
           MAX(s.year)::INT
      FROM results r
      JOIN races   ra ON r.race_id    = ra.id
      JOIN seasons s  ON ra.season_id = s.id
     WHERE r.constructor_id = p_constructor_id;
$$ LANGUAGE SQL STABLE;


-- ============================================================
-- FUNÇÕES PARA DASHBOARD DE PILOTO
-- ============================================================

-- Função: primeiro e último ano do piloto em RESULTS
CREATE OR REPLACE FUNCTION fn_driver_years(p_driver_id INT)
RETURNS TABLE(primeiro_ano INT, ultimo_ano INT) AS $$
    SELECT MIN(s.year)::INT,
           MAX(s.year)::INT
      FROM results r
      JOIN races   ra ON r.race_id    = ra.id
      JOIN seasons s  ON ra.season_id = s.id
     WHERE r.driver_id = p_driver_id;
$$ LANGUAGE SQL STABLE;


-- Função: estatísticas do piloto por ano e circuito
-- Retorna: ano, circuito, pontos, vitórias, total de corridas
CREATE OR REPLACE FUNCTION fn_driver_stats(p_driver_id INT)
RETURNS TABLE(
    ano          INT,
    circuito     TEXT,
    pontos       NUMERIC,
    vitorias     INT,
    total_corridas INT
) AS $$
    -- Conceito: consulta com junções múltiplas, agregações e CASE WHEN
    SELECT
        s.year::INT                                             AS ano,
        c.name                                                  AS circuito,
        COALESCE(SUM(r.points), 0)                             AS pontos,
        COUNT(CASE WHEN r.position = '1' THEN 1 END)::INT     AS vitorias,
        COUNT(*)::INT                                           AS total_corridas
      FROM results r
      JOIN races    ra ON r.race_id     = ra.id
      JOIN seasons  s  ON ra.season_id  = s.id
      JOIN circuits c  ON ra.circuit_id = c.id
     WHERE r.driver_id = p_driver_id
     GROUP BY s.year, c.name
     ORDER BY s.year, c.name;
$$ LANGUAGE SQL STABLE;


-- ============================================================
-- FUNÇÕES PARA RELATÓRIOS DE ESCUDERIA
-- ============================================================

-- Função: Relatório 4 — pilotos da escuderia e suas vitórias
CREATE OR REPLACE FUNCTION fn_report_constructor_victories(p_constructor_id INT)
RETURNS TABLE(
    nome_completo TEXT,
    vitorias      INT
) AS $$
    -- Conceito: junção, agregação, filtro por escuderia
    SELECT
        d.given_name || ' ' || d.family_name AS nome_completo,
        COUNT(CASE WHEN r.position = '1' THEN 1 END)::INT AS vitorias
      FROM results r
      JOIN drivers d ON r.driver_id = d.id
     WHERE r.constructor_id = p_constructor_id
     GROUP BY d.given_name, d.family_name
     ORDER BY vitorias DESC, nome_completo;
$$ LANGUAGE SQL STABLE;


-- Função: Relatório 5 — resultados por status para uma escuderia
CREATE OR REPLACE FUNCTION fn_report_constructor_status(p_constructor_id INT)
RETURNS TABLE(
    status_nome TEXT,
    quantidade  INT
) AS $$
    -- Conceito: junção com tabela status, agregação por grupo
    SELECT
        st.status     AS status_nome,
        COUNT(*)::INT AS quantidade
      FROM results r
      JOIN status st ON r.status_id = st.id
     WHERE r.constructor_id = p_constructor_id
     GROUP BY st.status
     ORDER BY quantidade DESC;
$$ LANGUAGE SQL STABLE;


-- ============================================================
-- FUNÇÕES PARA RELATÓRIOS DE PILOTO
-- ============================================================

-- Função: Relatório 6 — pontos por ano com detalhes das corridas (piloto)
CREATE OR REPLACE FUNCTION fn_report_driver_points_by_year(p_driver_id INT)
RETURNS TABLE(
    ano          INT,
    corrida      TEXT,
    circuito     TEXT,
    pontos       NUMERIC,
    posicao      VARCHAR(5)
) AS $$
    -- Conceito: junções múltiplas, filtro por piloto, ordenação
    SELECT
        s.year::INT   AS ano,
        ra.race_name  AS corrida,
        c.name        AS circuito,
        r.points      AS pontos,
        r.position    AS posicao
      FROM results r
      JOIN races    ra ON r.race_id     = ra.id
      JOIN seasons  s  ON ra.season_id  = s.id
      JOIN circuits c  ON ra.circuit_id = c.id
     WHERE r.driver_id = p_driver_id
     ORDER BY s.year, ra.race_date;
$$ LANGUAGE SQL STABLE;


-- Função: Relatório 7 — resultados por status para um piloto
CREATE OR REPLACE FUNCTION fn_report_driver_status(p_driver_id INT)
RETURNS TABLE(
    status_nome TEXT,
    quantidade  INT
) AS $$
    SELECT
        st.status     AS status_nome,
        COUNT(*)::INT AS quantidade
      FROM results r
      JOIN status st ON r.status_id = st.id
     WHERE r.driver_id = p_driver_id
     GROUP BY st.status
     ORDER BY quantidade DESC;
$$ LANGUAGE SQL STABLE;
