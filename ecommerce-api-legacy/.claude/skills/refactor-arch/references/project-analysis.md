# Project analysis — heuristics (Phase 1)

Contents: 1. Procedure · 2. Language and framework · 3. Database · 4. Entry point · 5. Route inventory · 6. Domain · 7. Counting · 8. Architecture classification

## 1. Procedure

1. List the tree (excluding the ignored folders from SKILL.md rule 3).
2. Read the manifests (section 2). Versions come from the manifest; use the lockfile only to resolve a range (`^4.18.2` → installed `4.22.1`) and say which one you used.
3. Read **every** application source file with line numbers. The project is small enough; do not sample.
4. Fill sections 3–8 and print the Phase 1 block + the layer table.

## 2. Language and framework

| Manifest | Language | Framework signal (dependency **and** import) |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `flask` + `from flask import Flask`; `django` + `INSTALLED_APPS`; `fastapi` + `FastAPI()` |
| `package.json` | JavaScript / TypeScript (`tsconfig.json`, `.ts` files) | `express` + `require('express')` / `import express`; `fastify`; `@nestjs/core`; `koa` |
| `pom.xml`, `build.gradle(.kts)` | Java / Kotlin | `spring-boot-starter-web` + `@SpringBootApplication` |
| `composer.json` | PHP | `laravel/framework` + `Illuminate\`; `symfony/*` |
| `Gemfile` | Ruby | `rails` + `Rails.application`; `sinatra` |
| `go.mod` | Go | `gin-gonic/gin` + `gin.Default()`; `labstack/echo`; `net/http` only |
| `*.csproj` | C# | `Microsoft.AspNetCore` + `WebApplication.CreateBuilder` |

- No manifest → infer from file extensions and imports, and say "no manifest".
- Report the language runtime version only if declared (`engines.node`, `python_requires`, `.python-version`, `.nvmrc`).
- Dependencies line: every direct dependency except the framework itself; mark the unused ones later in Phase 2 (AP-19).

## 3. Database

- **Driver / ORM**: `sqlite3`, `psycopg`, `pymysql`, `pg`, `mysql2`, `mongodb`/`mongoose`; ORM `SQLAlchemy`/`Flask-SQLAlchemy`, `Django ORM`, `Sequelize`, `Prisma`, `TypeORM`, `Knex`.
- **Connection**: connection string or file path (`sqlite:///x.db`, `:memory:`, `DATABASE_URL`). Note if it is hardcoded (feeds AP-02/AP-07).
- **Tables**: `CREATE TABLE` statements, ORM model classes (`__tablename__`, class name in snake_case plural by default in Flask-SQLAlchemy = class name lowercased), migrations, `INSERT INTO` targets. List every table.
- **Seed**: where initial data comes from (seed script, boot-time inserts). Phase 3 must keep it working.

## 4. Entry point

Look, in order: `scripts.start` / `main` in `package.json`; `if __name__ == "__main__":` with `app.run`; `manage.py`; `Procfile`; `Dockerfile` `CMD`; the project README. Record the **exact boot command** and the **default port** (literal in `listen`/`run`, or config). Phase 3 must keep both.

## 5. Route inventory

Search all route declarations and list them as `METHOD path → handler (file:line)`:

| Stack | Patterns to grep |
|---|---|
| Flask | `@app.route(`, `@<bp>.route(`, `add_url_rule(`, `Blueprint(`, `methods=[...]` (default GET) |
| Express | `app.get(`/`post(`/`put(`/`patch(`/`delete(`, `router.<method>(`, `app.use('<prefix>', router)` |
| FastAPI | `@app.get(`, `@router.post(`, `APIRouter(prefix=` |
| Django | `path(`, `re_path(` in `urls.py` |
| Spring | `@GetMapping`, `@PostMapping`, `@RequestMapping` |

Combine prefixes (blueprint `url_prefix`, `app.use('/api', router)`). The count goes in `Endpoints:`; the list is reused by Phase 3 validation.

## 6. Domain

One line naming what the system does and its main entities, derived from table names, route paths and the README (e.g. "Library API (books, members, loans)"). Do not trust the folder name alone — confirm with routes and tables.

## 7. Counting

- `Source files`: application code only (rule 3 exclusions; do not count manifests, lockfiles, README, `api.http`, empty `__init__.py` — mention empty ones separately if present).
- Lines: total lines of those files, measured with a tool (`wc -l` or equivalent).

## 8. Architecture classification

Build this table (print it after the Phase 1 block):

| Layer | Exists? | Where | Violations seen |
|---|---|---|---|
| Config | yes/no | file | e.g. secrets inline in entry point |
| Models (data access) | | | e.g. SQL also in controllers |
| Views / Routes | | | |
| Controllers | | | |
| Services (if needed) | | | |
| Error handling | | | |
| Entry point | | | |

Then classify:

- **A — Monolith / unstructured**: no layer directories, or files that mix routing + SQL + business rules. This also applies when files are *named* `models`/`controllers` but each one covers several domains or several responsibilities, or when a single class owns connection, schema, routes and rules.
- **B — Partially layered**: layer directories exist (`models/`, `routes/`, `services/`...) but at least one layer is missing (typically controllers, config or a central error handler) or logic sits in the wrong layer (fat route handlers with ORM queries and rules).
- **C — Adequate MVC**: all layers present with correct responsibilities; only local issues remain.

The classification decides the Phase 3 target (see `mvc-guidelines.md` §4). State it in one line in the `Architecture:` field, e.g. `A — monolithic: 4 files, routes in the entry point, SQL + rules for 4 domains in one module`.
