# Anti-patterns catalog (Phase 2)

Severity scale (MVC + SOLID):
- **CRITICAL** — security hole or total lack of separation: exposes data/credentials, allows injection, or one unit owns everything (DB + rules + routing).
- **HIGH** — strong MVC/SOLID violation that makes maintenance and testing very hard: business logic in controllers/routes, tight coupling without DI, global mutable state, unsafe runtime config.
- **MEDIUM** — standardization, duplication, moderate performance (N+1), missing validation, scattered error handling, deprecated APIs.
- **LOW** — readability: names, magic numbers, logging by print, dead code.

How to use: for each entry, run the **signals** (grep patterns are regex hints, adapt to the language) and confirm by reading the code. Use the default severity unless an escalation rule applies. Each finding cites the playbook pattern (`T-nn`) that fixes it.

| Id | Default | Anti-pattern | Playbook |
|---|---|---|---|
| AP-01 | CRITICAL | Injection (SQL / command / code) | T-01 |
| AP-02 | CRITICAL | Hardcoded secrets / credentials | T-02 |
| AP-03 | CRITICAL | Sensitive data exposure (passwords, hashes, cards, secrets) | T-08 |
| AP-04 | CRITICAL | God class / god module | T-03 |
| AP-05 | CRITICAL | Dangerous endpoint without protection | T-13 |
| AP-06 | HIGH | Business logic in the wrong layer (fat controller/route) | T-04 |
| AP-07 | HIGH | Global mutable state / no dependency injection | T-05 |
| AP-08 | HIGH | Unsafe runtime configuration | T-02 |
| AP-09 | HIGH | Multi-step write without transaction | T-09 |
| AP-10 | MEDIUM | N+1 queries | T-07 |
| AP-11 | MEDIUM | Duplicated logic | T-10 |
| AP-12 | MEDIUM | Missing input validation | T-10 |
| AP-13 | MEDIUM | Scattered or swallowed error handling | T-06 |
| AP-14 | MEDIUM | Deprecated API or dependency | T-11 |
| AP-15 | MEDIUM | Responsibility in the wrong module | T-04 |
| AP-16 | LOW | Magic numbers / magic strings | T-12 |
| AP-17 | LOW | Poor naming | T-12 |
| AP-18 | LOW | print / console.log used as logging | T-12 |
| AP-19 | LOW | Dead code / unused imports and dependencies | T-12 |
| AP-20 | HIGH | Missing or fake authentication / authorization | T-13 |

---

## AP-01 — Injection (SQL / command / code) · CRITICAL
- **Signals**: a query string built with concatenation or interpolation of a variable: `"... WHERE x = '" + v + "'"`, `f"SELECT ... {v}"`, `` `SELECT ... ${v}` ``, `"..." % v`, `.format(` inside `execute(`/`query(`/`run(`/`all(`/`get(`; `str(x)` glued into SQL; `eval(`, `exec(`, `os.system(`, `subprocess(..., shell=True)`, `child_process.exec(` with request data.
- **Grep**: `execute\(.*(\+|f"|%|\.format)`, `(SELECT|INSERT|UPDATE|DELETE).*(\+ *\w|\$\{|\{\w+\})`.
- **Confirm**: trace the value back to the request (body, query string, path) — even numeric ids converted with `str()` count, because the pattern is copied to string fields.
- **Not a finding**: placeholders (`?`, `%s`, `$1`, `:name`) with a separate parameter tuple/array; ORM query builders.

## AP-02 — Hardcoded secrets / credentials · CRITICAL
- **Signals**: string literal assigned to a name containing `secret`, `key`, `token`, `password`, `pass`, `pwd`, `api_key`, `smtp`, `dsn`; prefixes `sk_`, `pk_live_`, `AKIA`; URLs with `user:password@`; `SECRET_KEY = '...'` / `app.config['SECRET_KEY'] = '...'`.
- **Grep**: `(?i)(secret|passw|pwd|token|api_?key|smtp_?(user|pass))\w*\s*[:=]\s*['"]`.
- **Escalate**: a production-looking key (`live`, real domain) — keep CRITICAL and say so.
- **Not a finding**: values read from environment with no literal fallback for secrets; obvious test fixtures inside test folders.

## AP-03 — Sensitive data exposure · CRITICAL
- **Signals**:
  - password stored in plain text, or "hashed" with `md5`, `sha1`, unsalted `sha256`, `base64`, truncation;
  - a serializer / `to_dict` / `SELECT *` result that includes `password`, `senha`, `pwd`, `hash`, returned by a route;
  - secrets, config, DB path, card numbers or tokens written to logs or returned by a status/health endpoint;
  - stack traces / exception text returned to the client (also AP-13).
- **Grep**: `md5\(|sha1\(|hashlib\.(md5|sha1)|btoa\(|toString\(['"]base64`, `['"](password|senha|pwd)['"]\s*:`, `console\.log\(.*(card|cc|key|token)`.

## AP-04 — God class / god module · CRITICAL
- **Signals**: one file/class that contains routing **and** data access **and** business rules; or a module serving ≥ 3 domains (e.g. products + users + orders + reports); or one class that opens the DB connection, creates the schema, seeds, registers routes and processes payments. Size helps (> ~300 lines concentrating the system) but responsibilities decide.
- **How to report**: `File: <file>:<first>-<last>` of the whole unit; Description lists the responsibilities found.
- **Downgrade to HIGH**: the file is large but serves one domain and one layer.

## AP-05 — Dangerous endpoint without protection · CRITICAL
- **Signals**: a route that executes SQL/code/commands received in the request, or wipes/resets the whole database or a whole table, with no identity check. Typical paths contain `query`, `exec`, `eval`, `reset`, `truncate`, `debug`.
- **Fix in Phase 3**: T-13 with the **admin** role; a raw-SQL endpoint is additionally limited to read-only statements. Never deferred.
- Ordinary admin/financial/report endpoints, user listings and deletes that are open to anonymous callers are **not** this entry: report them under AP-20.

## AP-20 — Missing or fake authentication / authorization · HIGH
- **Signals**:
  - no route checks identity (no guard, decorator or middleware reads a token or session);
  - login returns a constant or guessable "token" (`'fake-jwt-token-' + id`), or returns only the user's data with nothing to authenticate later requests;
  - tokens are issued but never verified on any route;
  - clients choose their own role or privilege (`role = data.get('role')` in sign-up/update without an admin check);
  - user listings, other users' data (orders, tasks, profile), financial/admin reports, catalog writes or account deletes reachable without authentication;
  - ownership never checked (any caller reads or edits any user's resources by changing the id).
- **Escalate to CRITICAL**: anonymous callers can read other users' personal or financial data, delete accounts, or grant themselves an admin role.
- **How to report**: one finding. `File:` the login handler (or the route table, if there is no login); `Also at:` every sensitive route left open. Recommendation: T-13, with the access level you propose for each route.
- **Never deferred.** Authentication is a security fix allowed by `mvc-guidelines.md` §5: Phase 3 implements T-13 on every route outside the public set.

## AP-06 — Business logic in the wrong layer · HIGH
- **Signals**:
  - route handler / controller with calculations, pricing/discount tiers, status machines, loops applying rules, more than ~30 lines of logic;
  - SQL or ORM calls (`cursor.execute`, `db.run`, `Model.query`, `session.add`) directly inside route handlers;
  - SQL in the entry point; side effects (emails, notifications) inline in handlers;
  - data-access module computing business rules (discount tiers inside the "model" of a report).
- **Partially layered projects**: a `services/` folder that exists but is unused while routes hold the rules is still AP-06.

## AP-07 — Global mutable state / no dependency injection · HIGH
- **Signals**: module-level variable reassigned at runtime (`global db_connection`, `let cache = {}` mutated, counters); a single shared DB connection created at import time (`check_same_thread=False`); dependencies instantiated inside the consumer (`new Database()` in a constructor, `import db` used everywhere with no way to swap); unbounded in-memory caches.
- **Grep**: `^\s*global\s`, `check_same_thread=False`, `^(let|var)\s+\w+\s*=\s*(\{|\[|0)`, `module\.exports\s*=\s*\{[^}]*(cache|state|total)`.

## AP-08 — Unsafe runtime configuration · HIGH
- **Signals**: `debug=True` / `DEBUG = True` hardcoded; bind `0.0.0.0` hardcoded together with debug; port hardcoded with no env override; CORS open to `*` with credentials; Werkzeug debugger reachable.
- **Grep**: `debug\s*=\s*True`, `app\.run\(.*0\.0\.0\.0`, `listen\(\s*\d{2,5}`.

## AP-09 — Multi-step write without transaction · HIGH
- **Signals**: two or more dependent INSERT/UPDATE/DELETE (order + items + stock; user + enrollment + payment) without `BEGIN/COMMIT/ROLLBACK`, `with conn:`, `session.begin()`, or equivalent; side effect performed before validation finishes (user created, then payment denied); nested callbacks where an error in step 3 leaves steps 1–2 committed.
- **Downgrade to MEDIUM**: steps are independent (logging rows).

## AP-10 — N+1 queries · MEDIUM
- **Signals**: a query executed inside a loop over the result of another query; `forEach`/`for` with a DB callback inside; ORM lazy relationship accessed in a loop (`for t in tasks: t.user.name`, `Model.query.get(x.fk)` inside a loop); `len(user.tasks)` per user; loading all rows to count them (`len(Model.query.all())`, `.all()` followed by Python filtering) instead of `COUNT`/`GROUP BY`.
- **Report** the loop range and the inner query lines.

## AP-11 — Duplicated logic · MEDIUM
- **Signals**: the same validation block in create and update; the same row→dict mapping in several functions; the same rule (e.g. "is overdue") copied in several handlers; a helper or model method that already implements it but is not used (cite both the copies and the unused helper).

## AP-12 — Missing input validation · MEDIUM
- **Signals**: request body used without null check (`dados.get` on a possibly `None` body → 500); type not checked before comparisons (`priority < 1` with a string → `TypeError`); `int(request.args[...])` / `parseInt` without guard; string methods called on values that may be numbers (`card.startsWith`); negative quantities/prices accepted; enum-like fields not checked; missing required fields only detected by a DB error.
- **Effect to cite**: 500 instead of 400, process crash, or invalid data stored.

## AP-13 — Scattered or swallowed error handling · MEDIUM
- **Signals**: bare `except:` or `except Exception: pass`; empty `catch {}`; callback `err` ignored (`(err, row) => { ... }` never reading `err`); identical try/except in every handler; `str(e)` / `err.message` returned to the client; wrong status for the cause (DB error → 404, everything → 200); no central handler (`@app.errorhandler`, Express `(err, req, res, next)`); mixed response formats (plain text vs JSON) for errors.

## AP-14 — Deprecated API or dependency · MEDIUM
Check every API call against the declared version of its library. Only report what is **confirmed** deprecated/removed for that version; if none, write `None found` and list what you checked.

| Stack | Deprecated / legacy usage | Modern equivalent | Since |
|---|---|---|---|
| Python | `datetime.utcnow()`, `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)` / `datetime.fromtimestamp(ts, timezone.utc)` | deprecated in 3.12 |
| Python | `imp`, `distutils`, `asynchat`, `asyncore` | `importlib`, `setuptools`, `asyncio` | removed in 3.12 |
| Python | `pkg_resources` | `importlib.metadata` / `importlib.resources` | deprecated (setuptools) |
| SQLAlchemy | `Query.get(id)` / `Model.query.get(id)` | `db.session.get(Model, id)` | legacy since 2.0 (emits `LegacyAPIWarning`) |
| SQLAlchemy | `Model.query` (legacy Query interface) | `db.session.execute(db.select(Model)...)` | legacy since 2.0 |
| Flask | `@app.before_first_request`, `app.json_encoder`, `FLASK_ENV` | app factory / `app.json` provider / `FLASK_DEBUG` | removed in 2.3 |
| Flask | `from flask import Markup, escape` | `from markupsafe import Markup, escape` | removed in 3.0 |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` / `Buffer.alloc(n)` | deprecated (DEP0005) |
| Node.js | `url.parse()` | `new URL()` | deprecated (DEP0169) |
| Node.js | `fs.exists()` | `fs.existsSync()` / `fs.promises.access()` | deprecated (DEP0034) |
| Node.js | `crypto.createCipher()` | `crypto.createCipheriv()` | removed in Node 22 |
| Express | `require('body-parser')` with Express ≥ 4.16 | `express.json()` / `express.urlencoded()` | built-in since 4.16 |
| Express | `res.send(status, body)`, `req.param()`, `res.sendfile()` | `res.status(s).send(b)`, `req.params/query/body`, `res.sendFile()` | deprecated in 4, removed in 5 |
| Any | packages marked `"deprecated"` in the lockfile; unmaintained packages (`request`) | maintained alternative / upgrade of the direct dependency that pulls them | — |

- In a lockfile, `grep -n '"deprecated"'` and report the package, line and which direct dependency pulls it.
- At validation time, running with warnings enabled (`python -W default`, `node --pending-deprecation`) confirms runtime deprecations.

## AP-15 — Responsibility in the wrong module · MEDIUM
- **Signals**: routes of resource X inside the module of resource Y (category CRUD in the reports router); a `utils` file mixing config + crypto + cache; a layer folder that exists but is unused (`services/` imported by nobody); helpers that duplicate model methods.

## AP-16 — Magic numbers / magic strings · LOW
- **Signals**: numeric literals in conditions (`if total > 10000`, `0.1`, `len(x) < 3`); lists of valid values repeated inline (`['pending', 'done', ...]`); status strings compared in many places (`"PAID"`); version strings duplicated. Note when named constants already exist but are unused.

## AP-17 — Poor naming · LOW
- **Signals**: 1–2 letter names outside short loops (`u`, `e`, `p`, `cc`); names shadowing builtins (`id`, `type`, `list`, `input`); generic names (`Manager`, `AppManager`, `utils`, `data2`, `cursor2`); inconsistent language/casing. Public API field names (request/response) are part of the contract: recommend renaming internally only.

## AP-18 — print / console.log used as logging · LOW
- **Signals**: `print(` / `console.log(` for business events or errors, especially with PII (emails) — escalate to AP-03 if it prints secrets or card data.

## AP-19 — Dead code / unused imports and dependencies · LOW
- **Signals**: imports never referenced; functions/constants never called; dependencies declared in the manifest and never imported; variables exported but never read; empty `__init__.py` is fine (not a finding).
