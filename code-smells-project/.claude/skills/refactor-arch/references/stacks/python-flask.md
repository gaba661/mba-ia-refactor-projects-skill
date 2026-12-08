# Stack profile — Python / Flask

Load only when Phase 1 detects Flask. The generic references still apply; this file adds idioms and pitfalls.

## Detection
- `flask` in `requirements.txt`/`pyproject.toml`; `from flask import Flask`; `Flask(__name__)`.
- DB: `import sqlite3` (raw SQL) or `flask_sqlalchemy` / `SQLAlchemy()` (ORM). Tables: `CREATE TABLE` strings or `db.Model` subclasses (`__tablename__`, default = class name lowercased).
- Routes: `@app.route`, `@bp.route`, `app.add_url_rule`, `Blueprint(...)`, `register_blueprint(..., url_prefix=...)`. Default method is GET.
- Entry point: `if __name__ == "__main__": app.run(...)`; boot with `python app.py`.

## Install and boot
```
python3 -m venv .venv || uv venv .venv
.venv/bin/pip install -r requirements.txt   # or: uv pip install -p .venv -r requirements.txt
PORT=<free port> FLASK_DEBUG=0 .venv/bin/python app.py
```
Seed scripts (`python seed.py`) must run before boot when the README says so.

## Idiomatic MVC tree (keep the code at the project root if it was there)
```
config.py                      # Config class reading os.environ
database.py                    # raw SQL: get_db()/close_db() via flask.g, init_db(), seed
                               # ORM: db = SQLAlchemy() only
models/<entity>.py             # raw SQL functions or db.Model classes (+ to_dict without secrets)
services/<flow>_service.py     # cross-entity flows, transactions
controllers/<resource>_controller.py
routes/<resource>_routes.py    # Blueprint + add_url_rule/route → controller functions
middlewares/error_handler.py   # register_error_handlers(app)
utils/{validators,constants,security}.py
app.py                         # create_app() + `app = create_app()` + __main__ block
```
- Keep a module-level `app = create_app()` in `app.py` when other scripts import `app` (seed scripts, WSGI servers).
- Blueprints without `url_prefix` keep the exact original paths.
- Raw SQL with `sqlite3.Row` → `dict(row)` keeps the same JSON keys as before.

## Deprecated / legacy in this stack
| Usage | Replacement | Note |
|---|---|---|
| `datetime.utcnow()` | `datetime.now(timezone.utc).replace(tzinfo=None)` helper for naive columns | deprecated since Python 3.12 |
| `Model.query.get(id)` | `db.session.get(Model, id)` | SQLAlchemy 2.x legacy API |
| `Model.query.filter_by(...).all()` | `db.session.execute(db.select(Model).filter_by(...)).scalars().all()` | legacy, still works; modernize when touching the code |
| `@app.before_first_request` | create tables in `create_app()` inside `app.app_context()` | removed in Flask 2.3 |
| `from flask import Markup, escape` | `from markupsafe import ...` | removed in Flask 3.0 |
| `app.run(debug=True)` hardcoded | `FLASK_DEBUG` env / config | security (AP-08), not deprecation |

## Pitfalls
- Converting `models.py` into a `models/` package: delete `models.py` **and** `__pycache__/` first, or Python imports the stale module.
- Flask debug reloader starts two processes; stop the process group or boot with debug off.
- Flask-SQLAlchemy 3.x resolves `sqlite:///file.db` relative to the `instance/` folder — keep the same URI so data location does not move.
- `request.get_json()` returns `None` (or raises 415 on wrong content type); use `request.get_json(silent=True)` and validate.
- Comparing `int` with a JSON string (`"alta" < 1`) raises `TypeError` → validate types (T-10).
- A sqlite3 connection created at import with `check_same_thread=False` is shared across threads — replace with per-request connections (T-05).
- `werkzeug.security` (`generate_password_hash`, `check_password_hash`) ships with Flask: no new dependency for hashing.
- `itsdangerous.URLSafeTimedSerializer` ships with Flask: signed, expiring auth tokens (T-13) without a new dependency. Apply the guard as a decorator where routes are registered (`view_func=require_auth("admin")(controller.fn)`).
- `jsonify` sorts keys only with `app.json.sort_keys = True` (default in Flask ≥ 2.3 is True) — key order is not part of the contract; key set is.
