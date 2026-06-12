-- ============================================================
-- Script 04: Visões (Views)
-- Conceito: abstraem consultas complexas, facilitam reutilização
-- e permitem controle de acesso granular a subconjuntos dos dados
-- ============================================================


-- View: corridas da temporada mais recente com circuito, data e voltas
-- Utilizada no Dashboard do Admin (item 2)
CREATE OR REPLACE VIEW vw_corridas_temporada_recente AS
    -- Conceito: view com subconsulta, junção e agregação
    SELECT
        ra.race_name                          AS corrida,
        c.name                                AS circuito,
        ra.race_date                          AS data,
        ra.race_time                          AS horario,
        MAX(res.laps)                         AS voltas
    FROM races ra
    JOIN circuits c   ON ra.circuit_id = c.id
    JOIN results  res ON res.race_id   = ra.id
    WHERE ra.season_id = (
        SELECT id FROM seasons ORDER BY year DESC LIMIT 1
    )
    GROUP BY ra.race_name, c.name, ra.race_date, ra.race_time
    ORDER BY ra.race_date;


-- View: escuderias e total de pontos na temporada mais recente
-- Utilizada no Dashboard do Admin (item 3)
CREATE OR REPLACE VIEW vw_escuderias_temporada_recente AS
    SELECT
        con.name              AS escuderia,
        SUM(res.points)       AS total_pontos
    FROM results res
    JOIN races       ra  ON res.race_id        = ra.id
    JOIN constructors con ON res.constructor_id = con.id
    WHERE ra.season_id = (
        SELECT id FROM seasons ORDER BY year DESC LIMIT 1
    )
    GROUP BY con.name
    ORDER BY total_pontos DESC;


-- View: pilotos e total de pontos na temporada mais recente
-- Utilizada no Dashboard do Admin (item 4)
CREATE OR REPLACE VIEW vw_pilotos_temporada_recente AS
    SELECT
        d.given_name || ' ' || d.family_name AS piloto,
        SUM(res.points)                      AS total_pontos
    FROM results res
    JOIN races   ra ON res.race_id    = ra.id
    JOIN drivers d  ON res.driver_id  = d.id
    WHERE ra.season_id = (
        SELECT id FROM seasons ORDER BY year DESC LIMIT 1
    )
    GROUP BY d.given_name, d.family_name
    ORDER BY total_pontos DESC;


-- View: Relatório 1 — quantidade de resultados por status (todos)
CREATE OR REPLACE VIEW vw_relatorio1_status AS
    -- Conceito: junção entre results e status, agregação COUNT
    SELECT
        st.status         AS status_nome,
        COUNT(*)::INT     AS quantidade
    FROM results r
    JOIN status st ON r.status_id = st.id
    GROUP BY st.status
    ORDER BY quantidade DESC;


-- View: escuderias com quantidade de pilotos (para Relatório 3)
CREATE OR REPLACE VIEW vw_escuderias_contagem_pilotos AS
    SELECT
        con.name                            AS escuderia,
        COUNT(DISTINCT res.driver_id)::INT  AS qtd_pilotos
    FROM constructors con
    LEFT JOIN results res ON res.constructor_id = con.id
    GROUP BY con.name
    ORDER BY con.name;
