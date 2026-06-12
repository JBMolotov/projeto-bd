-- ============================================================
-- Script 05: Índices
-- Conceito: índices aceleram buscas em colunas frequentemente
-- filtradas ou usadas em junções, reduzindo varreduras sequenciais
-- ============================================================


-- Índice em results(constructor_id, position)
-- Otimiza: Relatório 4 (vitórias por escuderia) e Relatório 5 (status por escuderia)
-- Também usados nas funções fn_constructor_victories e fn_report_constructor_victories
CREATE INDEX IF NOT EXISTS idx_results_constructor_pos
    ON results(constructor_id, position);

-- Índice em results(driver_id, position)
-- Otimiza: Relatório 6 (pontos/ano por piloto), Relatório 7 (status por piloto)
-- Dashboard de piloto: funções fn_driver_years e fn_driver_stats
CREATE INDEX IF NOT EXISTS idx_results_driver_pos
    ON results(driver_id, position);

-- Índice em results(status_id)
-- Otimiza: Relatório 1 (status global), Relatório 5 e Relatório 7
CREATE INDEX IF NOT EXISTS idx_results_status
    ON results(status_id);

-- Índice em races(season_id)
-- Otimiza: views que filtram pela temporada mais recente
-- e consultas do dashboard admin
CREATE INDEX IF NOT EXISTS idx_races_season
    ON races(season_id);

-- Índice em cities(country_id, name)
-- Otimiza: Relatório 2 (busca de cidade brasileira pelo nome)
-- Filtro: country_id = <id do Brasil> AND name ILIKE '%cidade%'
CREATE INDEX IF NOT EXISTS idx_cities_country_name
    ON cities(country_id, ascii_name);

-- Índice em airports(airport_type_id)
-- Otimiza: Relatório 2 (filtro por medium_airport e large_airport)
CREATE INDEX IF NOT EXISTS idx_airports_type
    ON airports(airport_type_id);

-- Índice em airports(city_id)
-- Otimiza: Relatório 2 (join airports-cities para distância)
CREATE INDEX IF NOT EXISTS idx_airports_city
    ON airports(city_id);

-- Índice em results(race_id)
-- Otimiza: Relatório 3 (hierarquia de corridas por circuito)
-- e contagens de pilotos por corrida
CREATE INDEX IF NOT EXISTS idx_results_race
    ON results(race_id);
