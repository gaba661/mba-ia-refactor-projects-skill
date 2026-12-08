# MVC target architecture — guidelines (Phase 3)

Contents: 1. Layers · 2. Dependency direction · 3. Contract invariants · 4. Target tree by classification · 5. Allowed contract changes · 6. Deferred findings · 7. Done criteria

## 1. Layers and responsibilities

| Layer | Owns | Must NOT |
|---|---|---|
| **Config** | everything that varies by environment: port, host, debug, DB URL/path, secrets (token signing key), token lifetime, CORS origins. Read from environment variables with safe defaults (same defaults as the original for port/DB path). | contain secrets as literals. A missing secret in development → generate a random value at boot and log a warning; never crash the default boot. |
| **Database / connection** | creating connections/sessions, schema creation, seed data at boot (if the original seeded at boot). Connection per request (or a pool/session from the framework), provided by a factory. | live in module-level mutable globals reassigned at runtime. |
| **Model** | data access for one entity (all SQL/ORM for that entity lives here), entity-level rules (e.g. `is_overdue`), serialization of the entity **without sensitive fields**. | know about HTTP (no `request`, `res`, status codes). |
| **Service** (when a flow crosses entities) | business flows that touch several models: checkout, order creation with stock, reports. Transactions live here. | parse HTTP input or format HTTP responses. |
| **Controller** | the request flow: read input → validate → call model/service → map the result to status + body. Thin: no SQL, no business rules. | contain SQL/ORM queries or pricing/state rules. |
| **View / Routes** | in a JSON API the "view" is the route table (URL + method → controller) plus the response format (serializers). One routes module per resource. | contain logic or data access. |
| **Middlewares** | cross-cutting concerns: central error handler (maps domain errors to status codes, hides internals), auth guards (`require_auth(*roles)` with role/ownership check, T-13), request logging. | |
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
- **Authentication and authorization (AP-05, AP-20), with T-13:**
  - every route outside the public set (§5.1) requires `Authorization: Bearer <token>`: no token, a bad signature or an expired token → `401`; a valid token with a role that is not allowed, or a user who is not the owner → `403`;
  - called with a token of an allowed role, the route answers exactly as in the baseline (same status and shape);
  - login returns a signed, expiring token: add a `token` field to the existing response, or replace the fake value in the field that already exists. If the API has no login, add one (`POST <api prefix>/login`) using the credentials the users table already stores — the only new route allowed;
  - clients can no longer choose their own role: role fields sent by anonymous callers are ignored (default role); only an admin may set them;
  - dangerous endpoints (AP-05) keep their path and require the admin role; a raw-SQL endpoint also runs read-only. Never silently delete them.
  - Print the access policy (route → public / authenticated / owner / role) inside `## Contract Changes`.
- Password hashing upgrade (MD5/base64/plain → salted hash): existing stored passwords stop working; re-create seed data with the new hash.

Anything else that changes a response is a regression.

### 5.1 Access policy (how to classify each route for T-13)
- **Public**: health and index routes, login, self sign-up (forced to the default role), public catalog reads (products, courses), and a purchase flow that creates the buyer's account when the original does so (e.g. checkout).
- **Authenticated**: resources shared by every logged-in user in the domain (e.g. the tasks and categories of a team tool).
- **Owner or elevated role**: resources that belong to one user (`/users/<id>`, `/orders/user/<id>`, `/users/<id>/tasks`): the owner, or a role the code already treats as privileged.
- **Elevated role (admin, or another role the code already grants powers, e.g. manager)**: listing all users, reports and financial data, catalog writes, order status changes, deleting accounts or shared records, changing roles, admin endpoints.
- Use the roles the domain already has (`role`, `tipo`, `is_admin`); do not invent new ones. When unsure, pick the more restrictive level and say so in the policy table.

## 6. Deferred findings

Defer (list with reason in `## Findings Resolution`) findings whose fix needs a product decision or breaks the contract, e.g.:
- changing public field names or response formats;
- upgrading a dependency major version (e.g. to fix lockfile-deprecated transitive packages);
- schema migrations that would alter stored data formats.

**Never defer security findings**: injection, hardcoded secrets, sensitive data exposure, dangerous endpoints and missing authentication (AP-01, AP-02, AP-03, AP-05, AP-20) are always fixed in Phase 3, using the contract changes in §5.

## 7. Done criteria (Phase 3 checklist)

- [ ] Directory structure follows MVC for the classification
- [ ] Config extracted to a config module (no hardcoded secrets, debug off by default)
- [ ] Models abstract data access (no SQL outside models/database)
- [ ] Views/Routes separated from logic
- [ ] Controllers own the request flow; services own cross-entity rules
- [ ] Central error handling
- [ ] Every non-public route guarded by T-13 (token + role/ownership), following §5.1
- [ ] Clear entry point (composition root)
- [ ] App boots without errors
- [ ] Original endpoints respond as in the baseline (except §5 changes)
