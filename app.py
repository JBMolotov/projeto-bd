"""
app.py — Aplicação Flask para o Projeto Final de Laboratório de Bases de Dados
Fórmula 1 - FIA | USP São Carlos | SCC-541

Conceitos de BD demonstrados explicitamente:
  - Controle de acesso e autenticação via tabela USERS
  - Auditoria via USERS_LOG (login/logout)
  - Triggers (criação automática de usuários)
  - Funções/procedimentos armazenados (dashboards e relatórios)
  - Visões (views) para consultas reutilizáveis
  - Índices criados para otimização das consultas
  - Consultas com junções, agregações e filtros explícitos
"""

import os
import hashlib
from functools import wraps

import psycopg2
import psycopg2.extras
from flask import (
    Flask, session, redirect, url_for,
    render_template, request, flash, g
)

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

app = Flask(__name__)
app.secret_key = "f1_labbd_2026_secret_key_usp"

DB_CONFIG = {
    "host":     "localhost",
    "port":     5432,
    "dbname":   "lab_bd",
    "user":     "postgres",
    "password": "12345",
}


# ---------------------------------------------------------------------------
# Helpers de banco de dados
# ---------------------------------------------------------------------------

def get_db():
    """Retorna conexão com cursor DictCursor (resultados como dict)."""
    if "db" not in g:
        g.db = psycopg2.connect(
            **DB_CONFIG,
            cursor_factory=psycopg2.extras.DictCursor
        )
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def hash_password(password: str) -> str:
    """SHA-256 hex — mesmo algoritmo usado nas triggers SQL (pgcrypto digest)."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def query(sql: str, params=None, fetch: str = "all"):
    """Executa query e retorna resultados. fetch='all'|'one'|None."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
        if fetch == "all":
            return cur.fetchall()
        if fetch == "one":
            return cur.fetchone()
        conn.commit()
        return None


def execute(sql: str, params=None):
    """Executa DML (INSERT/UPDATE/DELETE) com commit."""
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(sql, params)
    conn.commit()


# ---------------------------------------------------------------------------
# Controle de acesso
# ---------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "userid" not in session:
            flash("Faça login para acessar esta página.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if session.get("tipo") not in roles:
                flash("Acesso não autorizado.", "danger")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return decorated
    return decorator


# ---------------------------------------------------------------------------
# Rota: Login / Logout
# ---------------------------------------------------------------------------

@app.route("/", methods=["GET"])
def index():
    if "userid" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "userid" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        login_input = request.form.get("login", "").strip()
        password    = request.form.get("password", "")

        # Conceito: autenticação via tabela USERS com senha em hash SHA-256
        # A consulta compara o hash fornecido com o armazenado na tabela
        user = query(
            """
            SELECT userid, login, tipo, id_original
              FROM users
             WHERE login    = %s
               AND password = %s
            """,
            (login_input, hash_password(password)),
            fetch="one"
        )

        if user:
            session["userid"]      = user["userid"]
            session["login"]       = user["login"]
            session["tipo"]        = user["tipo"]
            session["id_original"] = user["id_original"]

            # Resolve nome de exibição conforme tipo
            if user["tipo"] == "Admin":
                session["display_name"] = "Administrador"
            elif user["tipo"] == "Escuderia":
                row = query(
                    "SELECT name FROM constructors WHERE id = %s",
                    (user["id_original"],), fetch="one"
                )
                session["display_name"] = row["name"] if row else login_input
            else:  # Piloto
                row = query(
                    "SELECT given_name || ' ' || family_name AS nome FROM drivers WHERE id = %s",
                    (user["id_original"],), fetch="one"
                )
                session["display_name"] = row["nome"] if row else login_input

            # Conceito: auditoria — registra login em USERS_LOG
            execute(
                "INSERT INTO users_log (userid, action) VALUES (%s, 'LOGIN')",
                (user["userid"],)
            )

            flash(f"Bem-vindo(a), {session['display_name']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Login ou senha inválidos.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    # Conceito: auditoria — registra logout em USERS_LOG
    execute(
        "INSERT INTO users_log (userid, action) VALUES (%s, 'LOGOUT')",
        (session["userid"],)
    )
    session.clear()
    flash("Sessão encerrada.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Rota: Dashboard (Tela 2)
# ---------------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    tipo = session["tipo"]
    ctx  = {}

    if tipo == "Admin":
        # Item 1: totais
        ctx["total_pilotos"]    = query("SELECT COUNT(*) AS n FROM drivers",  fetch="one")["n"]
        ctx["total_escuderias"] = query("SELECT COUNT(*) AS n FROM constructors", fetch="one")["n"]
        ctx["total_temporadas"] = query("SELECT COUNT(*) AS n FROM seasons",   fetch="one")["n"]

        # Item 2: corridas da temporada mais recente (via view)
        # Conceito: uso de visão vw_corridas_temporada_recente
        ctx["corridas"]    = query("SELECT * FROM vw_corridas_temporada_recente")
        ctx["ano_recente"] = query("SELECT MAX(year) AS ano FROM seasons", fetch="one")["ano"]

        # Item 3: escuderias da temporada recente (via view)
        ctx["escuderias_recentes"] = query("SELECT * FROM vw_escuderias_temporada_recente")

        # Item 4: pilotos da temporada recente (via view)
        ctx["pilotos_recentes"] = query("SELECT * FROM vw_pilotos_temporada_recente")

    elif tipo == "Escuderia":
        cid = session["id_original"]
        # Conceito: uso de funções armazenadas para encapsular lógica do dashboard
        ctx["vitorias"]     = query("SELECT fn_constructor_victories(%s) AS n", (cid,), fetch="one")["n"]
        ctx["qtd_pilotos"]  = query("SELECT fn_constructor_pilot_count(%s) AS n", (cid,), fetch="one")["n"]
        row_anos = query("SELECT * FROM fn_constructor_years(%s)", (cid,), fetch="one")
        ctx["primeiro_ano"] = row_anos["primeiro_ano"] if row_anos else "—"
        ctx["ultimo_ano"]   = row_anos["ultimo_ano"]   if row_anos else "—"

    else:  # Piloto
        did = session["id_original"]
        # Conceito: funções armazenadas para estatísticas do piloto
        row_anos = query("SELECT * FROM fn_driver_years(%s)", (did,), fetch="one")
        ctx["primeiro_ano"] = row_anos["primeiro_ano"] if row_anos else "—"
        ctx["ultimo_ano"]   = row_anos["ultimo_ano"]   if row_anos else "—"

        # Estatísticas por ano/circuito
        ctx["stats"] = query("SELECT * FROM fn_driver_stats(%s)", (did,))

        # Nome da escuderia mais recente do piloto
        row_esc = query(
            """
            SELECT con.name AS escuderia
              FROM results r
              JOIN races       ra  ON r.race_id        = ra.id
              JOIN seasons     s   ON ra.season_id     = s.id
              JOIN constructors con ON r.constructor_id = con.id
             WHERE r.driver_id = %s
             ORDER BY s.year DESC
             LIMIT 1
            """,
            (did,), fetch="one"
        )
        ctx["escuderia_piloto"] = row_esc["escuderia"] if row_esc else "—"

    return render_template("dashboard.html", **ctx)


# ---------------------------------------------------------------------------
# Rota: Relatórios (Tela 3)
# ---------------------------------------------------------------------------

@app.route("/relatorios")
@login_required
def relatorios():
    return render_template("relatorios.html")


# ---------------------------------------------------------------------------
# Relatório 1 (Admin): Quantidade de resultados por status
# ---------------------------------------------------------------------------

@app.route("/relatorios/1")
@login_required
@role_required("Admin")
def relatorio1():
    # Conceito: uso da view vw_relatorio1_status
    rows = query("SELECT * FROM vw_relatorio1_status")
    return render_template("relatorio.html",
        titulo="Relatório 1 — Resultados por Status",
        colunas=["Status", "Quantidade"],
        dados=rows,
        numero=1
    )


# ---------------------------------------------------------------------------
# Relatório 2 (Admin): Aeroportos a ≤100 km de cidade brasileira
# ---------------------------------------------------------------------------

@app.route("/relatorios/2", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def relatorio2():
    rows        = None
    cidade_nome = None

    if request.method == "POST":
        cidade_nome = request.form.get("cidade", "").strip()

        # Conceito: consulta com função geográfica (Haversine) para cálculo de distância,
        # junções múltiplas (cities, airports, airport_types, countries),
        # filtro por país (Brasil) e tipo de aeroporto
        # O índice idx_cities_country_name acelera a busca por nome de cidade no Brasil
        # O índice idx_airports_type acelera o filtro de tipo de aeroporto
        sql = """
        WITH brasil AS (
            -- Obtém o id do país Brasil
            SELECT id FROM countries WHERE code = 'BR'
        ),
        cidades_br AS (
            -- Filtra cidades brasileiras pelo nome (case-insensitive)
            -- Índice idx_cities_country_name otimiza este filtro
            SELECT c.id, c.name, c.ascii_name, c.latitude, c.longitude
              FROM cities c
             WHERE c.country_id = (SELECT id FROM brasil)
               AND (c.name ILIKE %s OR c.ascii_name ILIKE %s)
        )
        SELECT
            cb.name                         AS cidade_pesquisada,
            a.iata_code                     AS codigo_iata,
            a.name                          AS nome_aeroporto,
            c_aero.name                     AS cidade_aeroporto,
            -- Fórmula de Haversine para distância em km
            ROUND((
                2 * 6371 * asin(sqrt(
                    power(sin(radians((a.latitude_deg  - cb.latitude)  / 2)), 2) +
                    cos(radians(cb.latitude)) *
                    cos(radians(a.latitude_deg)) *
                    power(sin(radians((a.longitude_deg - cb.longitude) / 2)), 2)
                ))
            )::NUMERIC, 2)                  AS distancia_km,
            at2.type                        AS tipo_aeroporto
          FROM cidades_br cb
          -- Junção com aeroportos brasileiros
          JOIN airports a
            ON a.city_id IN (
                SELECT id FROM cities WHERE country_id = (SELECT id FROM brasil)
               )
          -- Índice idx_airports_type otimiza este filtro
          JOIN airport_types at2 ON a.airport_type_id = at2.id
          -- Cidade onde está o aeroporto
          LEFT JOIN cities c_aero ON a.city_id = c_aero.id
         WHERE at2.type IN ('medium_airport', 'large_airport')
           AND (
               2 * 6371 * asin(sqrt(
                   power(sin(radians((a.latitude_deg  - cb.latitude)  / 2)), 2) +
                   cos(radians(cb.latitude)) *
                   cos(radians(a.latitude_deg)) *
                   power(sin(radians((a.longitude_deg - cb.longitude) / 2)), 2)
               ))
           ) <= 100
         ORDER BY cb.name, distancia_km
        """
        pattern = f"%{cidade_nome}%"
        rows = query(sql, (pattern, pattern))

    return render_template("relatorio2.html",
        titulo="Relatório 2 — Aeroportos próximos a cidade brasileira",
        rows=rows,
        cidade_nome=cidade_nome,
        numero=2
    )


# ---------------------------------------------------------------------------
# Relatório 3 (Admin): Escuderias + hierarquia de corridas por circuito
# ---------------------------------------------------------------------------

@app.route("/relatorios/3")
@login_required
@role_required("Admin")
def relatorio3():
    # Parte A: escuderias com contagem de pilotos (via view)
    escuderias = query("SELECT * FROM vw_escuderias_contagem_pilotos")

    # Parte B: relatório hierárquico usando GROUPING SETS
    # Conceito: GROUPING SETS para relatório em 3 níveis hierárquicos
    #   Nível 0 (GROUPING=3): total de corridas
    #   Nível 1 (GROUPING=1): corridas por circuito
    #   Nível 2 (GROUPING=0): corrida individual
    sql_hierarquico = """
    SELECT
        c.name                              AS circuito,
        ra.race_name                        AS corrida,
        ra.race_date                        AS data_corrida,
        COUNT(DISTINCT ra.id)::INT          AS qtd_corridas,
        MIN(res.laps)                       AS min_voltas,
        ROUND(AVG(res.laps)::NUMERIC, 1)    AS media_voltas,
        MAX(res.laps)                       AS max_voltas,
        COUNT(DISTINCT res.driver_id)::INT  AS qtd_pilotos,
        GROUPING(c.name, ra.race_name)      AS nivel
      FROM races ra
      JOIN circuits c   ON ra.circuit_id = c.id
      -- Índice idx_results_race otimiza esta junção
      JOIN results  res ON res.race_id   = ra.id
     GROUP BY GROUPING SETS (
         (),                                 -- Nível 0: total geral
         (c.name),                           -- Nível 1: por circuito
         (c.name, ra.race_name, ra.race_date) -- Nível 2: por corrida
     )
     ORDER BY circuito NULLS FIRST, data_corrida NULLS FIRST
    """
    hierarquia = query(sql_hierarquico)

    return render_template("relatorio3.html",
        titulo="Relatório 3 — Escuderias e Hierarquia de Corridas",
        escuderias=escuderias,
        hierarquia=hierarquia,
        numero=3
    )


# ---------------------------------------------------------------------------
# Relatório 4 (Escuderia): Pilotos e vitórias
# ---------------------------------------------------------------------------

@app.route("/relatorios/4")
@login_required
@role_required("Escuderia")
def relatorio4():
    cid = session["id_original"]
    # Conceito: função armazenada fn_report_constructor_victories
    rows = query("SELECT * FROM fn_report_constructor_victories(%s)", (cid,))
    return render_template("relatorio.html",
        titulo="Relatório 4 — Pilotos e Vitórias da Escuderia",
        colunas=["Piloto", "Vitórias"],
        dados=rows,
        numero=4
    )


# ---------------------------------------------------------------------------
# Relatório 5 (Escuderia): Resultados por status
# ---------------------------------------------------------------------------

@app.route("/relatorios/5")
@login_required
@role_required("Escuderia")
def relatorio5():
    cid = session["id_original"]
    # Conceito: função armazenada fn_report_constructor_status
    rows = query("SELECT * FROM fn_report_constructor_status(%s)", (cid,))
    return render_template("relatorio.html",
        titulo="Relatório 5 — Resultados por Status da Escuderia",
        colunas=["Status", "Quantidade"],
        dados=rows,
        numero=5
    )


# ---------------------------------------------------------------------------
# Relatório 6 (Piloto): Pontos por ano
# ---------------------------------------------------------------------------

@app.route("/relatorios/6")
@login_required
@role_required("Piloto")
def relatorio6():
    did = session["id_original"]
    # Conceito: função armazenada fn_report_driver_points_by_year
    rows = query("SELECT * FROM fn_report_driver_points_by_year(%s)", (did,))
    return render_template("relatorio6.html",
        titulo="Relatório 6 — Pontos por Ano do Piloto",
        rows=rows,
        numero=6
    )


# ---------------------------------------------------------------------------
# Relatório 7 (Piloto): Resultados por status
# ---------------------------------------------------------------------------

@app.route("/relatorios/7")
@login_required
@role_required("Piloto")
def relatorio7():
    did = session["id_original"]
    # Conceito: função armazenada fn_report_driver_status
    rows = query("SELECT * FROM fn_report_driver_status(%s)", (did,))
    return render_template("relatorio.html",
        titulo="Relatório 7 — Resultados por Status do Piloto",
        colunas=["Status", "Quantidade"],
        dados=rows,
        numero=7
    )


# ---------------------------------------------------------------------------
# Ação Admin: Cadastrar Escuderia
# ---------------------------------------------------------------------------

@app.route("/admin/escuderias/novo", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def admin_nova_escuderia():
    # Carrega países para o select
    paises = query("SELECT id, name FROM countries ORDER BY name")

    if request.method == "POST":
        constructor_ref = request.form.get("constructor_ref", "").strip()
        name            = request.form.get("name", "").strip()
        country_id      = request.form.get("country_id") or None
        wikipedia_url   = request.form.get("wikipedia_url", "").strip() or None

        if not constructor_ref or not name:
            flash("constructor_ref e nome são obrigatórios.", "danger")
            return render_template("admin_nova_escuderia.html", paises=paises)

        try:
            # O trigger tr_constructor_user_sync é acionado automaticamente
            # e cria o usuário correspondente em USERS
            execute(
                """
                INSERT INTO constructors (constructor_ref, name, country_id, wikipedia_url)
                VALUES (%s, %s, %s, %s)
                """,
                (constructor_ref, name, country_id, wikipedia_url)
            )
            flash(f"Escuderia '{name}' cadastrada com sucesso! "
                  f"Login: {constructor_ref}_c", "success")
            return redirect(url_for("dashboard"))
        except Exception as e:
            get_db().rollback()
            flash(f"Erro ao cadastrar escuderia: {e}", "danger")

    return render_template("admin_nova_escuderia.html", paises=paises)


# ---------------------------------------------------------------------------
# Ação Admin: Cadastrar Piloto
# ---------------------------------------------------------------------------

@app.route("/admin/pilotos/novo", methods=["GET", "POST"])
@login_required
@role_required("Admin")
def admin_novo_piloto():
    paises = query("SELECT id, name FROM countries ORDER BY name")

    if request.method == "POST":
        driver_ref    = request.form.get("driver_ref", "").strip()
        given_name    = request.form.get("given_name", "").strip()
        family_name   = request.form.get("family_name", "").strip()
        date_of_birth = request.form.get("date_of_birth", "").strip() or None
        country_id    = request.form.get("country_id") or None

        if not driver_ref or not given_name or not family_name:
            flash("driver_ref, nome e sobrenome são obrigatórios.", "danger")
            return render_template("admin_novo_piloto.html", paises=paises)

        try:
            # O trigger tr_driver_user_sync cria o usuário automaticamente
            execute(
                """
                INSERT INTO drivers (driver_ref, given_name, family_name, date_of_birth, country_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (driver_ref, given_name, family_name, date_of_birth, country_id)
            )
            flash(f"Piloto '{given_name} {family_name}' cadastrado com sucesso! "
                  f"Login: {driver_ref}_d", "success")
            return redirect(url_for("dashboard"))
        except Exception as e:
            get_db().rollback()
            flash(f"Erro ao cadastrar piloto: {e}", "danger")

    return render_template("admin_novo_piloto.html", paises=paises)


# ---------------------------------------------------------------------------
# Ação Escuderia: Buscar piloto por sobrenome
# ---------------------------------------------------------------------------

@app.route("/escuderia/buscar-piloto", methods=["GET", "POST"])
@login_required
@role_required("Escuderia")
def escuderia_buscar_piloto():
    resultados  = None
    sobrenome   = None

    if request.method == "POST":
        sobrenome = request.form.get("sobrenome", "").strip()

        if sobrenome:
            # Conceito: consulta com junção e filtro por escuderia e sobrenome
            # Verifica se o piloto já correu pela escuderia logada via tabela RESULTS
            resultados = query(
                """
                SELECT DISTINCT
                    d.given_name || ' ' || d.family_name AS nome_completo,
                    d.date_of_birth                      AS data_nascimento,
                    co.name                              AS pais
                  FROM drivers d
                  JOIN results res ON res.driver_id      = d.id
                  JOIN countries co ON d.country_id      = co.id
                 WHERE res.constructor_id = %s
                   AND d.family_name ILIKE %s
                 ORDER BY d.family_name, d.given_name
                """,
                (session["id_original"], f"%{sobrenome}%")
            )

            if not resultados:
                flash(f"Nenhum piloto com sobrenome '{sobrenome}' "
                      "encontrado para esta escuderia.", "info")

    return render_template("escuderia_buscar_piloto.html",
        resultados=resultados,
        sobrenome=sobrenome
    )


# ---------------------------------------------------------------------------
# Ação Escuderia: Inserir pilotos por arquivo
# ---------------------------------------------------------------------------

@app.route("/escuderia/importar-pilotos", methods=["GET", "POST"])
@login_required
@role_required("Escuderia")
def escuderia_importar_pilotos():
    resultados = []

    if request.method == "POST":
        caminho = request.form.get("caminho_arquivo", "").strip()

        if not caminho:
            flash("Informe o caminho do arquivo.", "danger")
            return render_template("escuderia_importar_pilotos.html", resultados=resultados)

        if not os.path.exists(caminho):
            flash(f"Arquivo não encontrado: {caminho}", "danger")
            return render_template("escuderia_importar_pilotos.html", resultados=resultados)

        with open(caminho, "r", encoding="utf-8") as f:
            linhas = f.readlines()

        for i, linha in enumerate(linhas, start=1):
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue

            partes = [p.strip() for p in linha.split(",")]
            if len(partes) < 5:
                resultados.append({
                    "linha": i,
                    "status": "erro",
                    "msg": f"Formato inválido (esperado: driver_ref,given_name,family_name,date_of_birth,country_id): '{linha}'"
                })
                continue

            driver_ref, given_name, family_name, date_of_birth, country_id_str = partes[:5]
            country_id = int(country_id_str) if country_id_str.isdigit() else None

            # Verifica se já existe piloto com mesmo nome e sobrenome
            existente = query(
                """
                SELECT id FROM drivers
                 WHERE given_name   ILIKE %s
                   AND family_name  ILIKE %s
                """,
                (given_name, family_name),
                fetch="one"
            )
            if existente:
                resultados.append({
                    "linha": i,
                    "status": "ignorado",
                    "msg": f"Piloto '{given_name} {family_name}' já existe (id={existente['id']})"
                })
                continue

            try:
                # O trigger tr_driver_user_sync cria o usuário automaticamente
                execute(
                    """
                    INSERT INTO drivers (driver_ref, given_name, family_name, date_of_birth, country_id)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (driver_ref, given_name, family_name,
                     date_of_birth if date_of_birth else None,
                     country_id)
                )
                resultados.append({
                    "linha": i,
                    "status": "ok",
                    "msg": f"Piloto '{given_name} {family_name}' inserido. Login: {driver_ref}_d"
                })
            except Exception as e:
                get_db().rollback()
                resultados.append({
                    "linha": i,
                    "status": "erro",
                    "msg": f"Erro ao inserir '{given_name} {family_name}': {e}"
                })

    return render_template("escuderia_importar_pilotos.html", resultados=resultados)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
