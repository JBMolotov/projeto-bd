#!/usr/bin/env python3
"""
setup_db.py — Inicializa o banco de dados para o Projeto Final de LabBd.

Executa os scripts SQL na ordem correta:
  01_users_tables.sql  → cria tabelas USERS e USERS_LOG
  02_triggers.sql      → cria triggers e popula USERS
  03_functions.sql     → cria funções/procedimentos armazenados
  04_views.sql         → cria visões
  05_indexes.sql       → cria índices

Uso:
    python3 setup_db.py
"""

import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

DB_CONFIG = {
    "host":     "localhost",
    "port":     5432,
    "dbname":   "lab_bd",
    "user":     "postgres",
    "password": "12345",
}

SQL_DIR = os.path.join(os.path.dirname(__file__), "sql")

SCRIPTS = [
    "01_users_tables.sql",
    "02_triggers.sql",
    "03_functions.sql",
    "04_views.sql",
    "05_indexes.sql",
]


def run_script(conn, path: str) -> None:
    print(f"  Executando {os.path.basename(path)}...", end=" ")
    with open(path, "r", encoding="utf-8") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print("OK")


def main() -> None:
    print("=== Setup do Banco de Dados — F1 LabBd ===\n")

    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Erro ao conectar ao banco: {e}")
        sys.exit(1)

    try:
        for script in SCRIPTS:
            path = os.path.join(SQL_DIR, script)
            if not os.path.exists(path):
                print(f"  AVISO: {script} não encontrado, pulando.")
                continue
            run_script(conn, path)
    except Exception as e:
        conn.rollback()
        print(f"\nErro ao executar script: {e}")
        sys.exit(1)
    finally:
        conn.close()

    print("\n=== Setup concluído com sucesso! ===")
    print("Execute 'python3 app.py' para iniciar a aplicação.")


if __name__ == "__main__":
    main()
