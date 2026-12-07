# MVC target architecture — guidelines (Phase 3)

Contents: 1. Layers · 2. Dependency direction · 3. Contract invariants · 4. Target tree by classification · 5. Allowed contract changes · 6. Deferred findings · 7. Done criteria

## 1. Layers and responsibilities

| Layer | Owns | Must NOT |
|---|---|---|
| **Config** | everything that varies by environment: port, host, debug, DB URL/path, secrets, CORS origins, admin tokens. Read from environment variables with safe defaults (same defaults as the original for port/DB path). | contain secrets as literals. A missing secret in development → generate a random value at boot and log a warning; never crash the default boot. |
| **Database / connection** | creating connections/sessions, schema creation, seed data at boot (if the original seeded at boot). Connection per request (or a pool/session from the framework), provided by a factory. | live in module-level mutable globals reassigned at runtime. |
| **Model** | data access for one entity (all SQL/ORM for that entity lives here), entity-level rules (e.g. `is_overdue`), serialization of the entity **without sensitive fields**. | know about HTTP (no `request`, `res`, status codes). |
| **Service** (when a flow crosses entities) | business flows that touch several models: checkout, order creation with stock, reports. Transactions live here. | parse HTTP input or format HTTP responses. |
| **Controller** | the request flow: read input → validate → call model/service → map the result to status + body. Thin: no SQL, no business rules. | contain SQL/ORM queries or pricing/state rules. |
| **View / Routes** | in a JSON API the "view" is the route table (URL + method → controller) plus the response format (serializers). One routes module per resource. | contain logic or data access. |
| **Middlewares** | cross-cutting concerns: central error handler (maps domain errors to status codes, hides internals), auth guards (e.g. admin token), request logging. | |
| **Entry point / composition root** | create the app, load config, wire dependencies, register routes and error handlers, start the server with the original command. | contain routes with logic or SQL. |

Validation helpers and constants may live in `utils/` (or `validators/`, `constants`), imported by controllers/services.

## 2. Dependency direction

`routes → controllers → services → models → database`; `config`, `errors/middlewares` and `utils` are cross-cutting. A lower layer never imports an upper one (models never import controllers; nothing imports the entry point except the boot script and tests/seed).

## 3. Contract invariants (must hold after Phase 3)

- Same boot command (`python app.py`, `npm start`...) and same default port; port overridable by `PORT` env var.
- Every route keeps its method and path. No route removed or renamed.
- Request field names are kept, even if ugly (`usr`, `eml`, `pwd`, `c_id`): rename only internally.
- Success responses: same status code and same JSON shape/keys/envelope (e.g. `{"dados": ..., "sucesso": true}`), same plain-text bodies where the original returned text.
- Error responses on the same paths keep their status code unless §5 allows a change.
- Seed data and default data still load the same way (boot-time or seed script).
- No new dependencies; no major upgrades.

## 4. Target tree by classification

Keep the project's code root: if code lives at the root, the new tree is at the root; if it lives in `src/`, it stays in `src/`. Use the stack profile (`stacks/*.md`) for idiomatic names.

**A — Monolith**: full restructure.
```
<root>/
├── config/ (or config.py)       # settings from env
├── database/ (or database.py)   # connection factory, schema, seed
├── models/                      # one module per entity
├── services/                    # cross-entity flows (only if needed)
├── controllers/                 # one per resource
├── routes/ (or views/)          # one router/blueprint per resource
├── middlewares/                 # error handler, guards
├── utils/                       # validators, constants, security helpers
└── <entry point>                # composition root, same file name as before
```
Old god files are deleted once their content has moved. When a new package has the same name as an old module (`models.py` → `models/`), delete the old file **and** its cache (`__pycache__`) first.

**B — Partially layered**: keep existing folders and file names that are already correct; add the missing layers (usually `controllers/`, config, central error handler, app factory); move misplaced code (e.g. routes of resource X out of resource Y's module, rules out of routes into controllers/services, use existing unused helpers/services instead of duplicates). Print which files did not need changes.

**C — Adequate MVC**: no restructure; fix findings in place.

## 5. Allowed contract changes (security only — always list them in `## Contract Changes`)

- Removing passwords, hashes, secrets, config internals or DB paths from responses.
- Fixing injection: payloads that used to bypass logic (e.g. `' OR '1'='1' --` login) now fail normally; inputs with quotes that used to cause 500 now work.
- Error paths: an unhandled 500 or a process crash caused by bad input becomes a 400/404/422 with a generic JSON message; exception text is no longer returned.
- Dangerous endpoints (AP-05 CRITICAL only: routes that execute client-supplied SQL/code or wipe the whole database): keep the path, protect it by configuration — disabled by default or requiring an admin token from the environment (`403` without it). Never silently delete them. Ordinary admin/report endpoints and single-resource deletes are **not** in this group: they keep answering as before (see §6).
- Password hashing upgrade (MD5/base64/plain → salted hash): existing stored passwords stop working; re-create seed data with the new hash.

Anything else that changes a response is a regression.

## 6. Deferred findings

Defer (list with reason in `## Findings Resolution`) findings whose fix needs a product decision or breaks the contract, e.g.:
- adding authentication to every route of a public API, including admin/report endpoints and single-resource deletes that were open in the original;
- changing public field names or response formats;
- upgrading a dependency major version (e.g. to fix lockfile-deprecated transitive packages);
- schema migrations that would alter stored data formats.

## 7. Done criteria (Phase 3 checklist)

- [ ] Directory structure follows MVC for the classification
- [ ] Config extracted to a config module (no hardcoded secrets, debug off by default)
- [ ] Models abstract data access (no SQL outside models/database)
- [ ] Views/Routes separated from logic
- [ ] Controllers own the request flow; services own cross-entity rules
- [ ] Central error handling
- [ ] Clear entry point (composition root)
- [ ] App boots without errors
- [ ] Original endpoints respond as in the baseline (except §5 changes)
