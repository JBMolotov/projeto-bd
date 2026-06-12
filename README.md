# F1 LabBd — Projeto Final SCC-541

Aplicação web para exploração da base de dados da Fórmula 1 (FIA),
desenvolvida com **Python/Flask** e **PostgreSQL**.

## Requisitos

- Python 3.10+
- PostgreSQL 14+ com banco `lab_bd` populado
- Pacotes Python: `Flask`, `psycopg2-binary`

## Instalação

```bash
# Na pasta projeto_final/
pip3 install -r requirements.txt
```

## Configuração do Banco

Edite `app.py` e `setup_db.py` se necessário (host/porta/senha):

```python
DB_CONFIG = {
    "host":     "localhost",
    "port":     5432,
    "dbname":   "lab_bd",
    "user":     "postgres",
    "password": "12345",
}
```

## Inicialização do Banco

Execute **uma vez** para criar tabelas, triggers, funções, views e índices:

```bash
python3 setup_db.py
```

Isso executará os scripts SQL na ordem:
1. `sql/01_users_tables.sql` — Tabelas USERS e USERS_LOG
2. `sql/02_triggers.sql` — Triggers + população de USERS
3. `sql/03_functions.sql` — Funções/procedimentos armazenados
4. `sql/04_views.sql` — Visões
5. `sql/05_indexes.sql` — Índices

## Execução

```bash
python3 app.py
```

Acesse: **http://localhost:5000**

## Credenciais de Acesso

| Tipo       | Login           | Senha          |
|------------|-----------------|----------------|
| Admin      | `admin`         | `admin`        |
| Escuderia  | `mclaren_c`     | `mclaren`      |
| Piloto     | `hamilton_d`    | `hamilton`     |

> Para qualquer escuderia: `<constructor_ref>_c` / `<constructor_ref>`
> Para qualquer piloto: `<driver_ref>_d` / `<driver_ref>`

## Estrutura do Projeto

```
projeto_final/
├── app.py                  # Aplicação Flask principal
├── setup_db.py             # Script de inicialização do banco
├── requirements.txt        # Dependências Python
├── README.md               # Este arquivo
├── sql/
│   ├── 01_users_tables.sql # USERS, USERS_LOG
│   ├── 02_triggers.sql     # Triggers + população inicial
│   ├── 03_functions.sql    # Funções/procedimentos
│   ├── 04_views.sql        # Visões
│   └── 05_indexes.sql      # Índices
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── relatorios.html
    ├── relatorio.html      # Template genérico de relatório
    ├── relatorio2.html     # Aeroportos
    ├── relatorio3.html     # Hierarquia GROUPING SETS
    ├── relatorio6.html     # Pontos por ano (piloto)
    ├── admin_nova_escuderia.html
    ├── admin_novo_piloto.html
    ├── escuderia_buscar_piloto.html
    └── escuderia_importar_pilotos.html
```

## Funcionalidades por Tipo de Usuário

### Admin
- Dashboard: totais, corridas/escuderias/pilotos da temporada recente
- Cadastrar escuderia (trigger cria usuário automaticamente)
- Cadastrar piloto (trigger cria usuário automaticamente)
- Relatório 1: resultados por status
- Relatório 2: aeroportos a ≤100 km de cidade brasileira (Haversine)
- Relatório 3: escuderias + hierarquia GROUPING SETS

### Escuderia
- Dashboard: vitórias, pilotos, período (via funções armazenadas)
- Buscar piloto por sobrenome
- Importar pilotos por arquivo CSV
- Relatório 4: pilotos e vitórias
- Relatório 5: resultados por status

### Piloto
- Dashboard: período, estatísticas por ano/circuito
- Relatório 6: pontos por ano
- Relatório 7: resultados por status
