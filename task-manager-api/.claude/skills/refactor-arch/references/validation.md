# Validation (Phase 3)

Goal: prove that the refactored app boots and that every original endpoint still answers like before. Everything here runs in the project's own runtime; nothing is installed globally and nothing is written inside the project except what the refactor itself changes.

## 1. Runtime preparation
- **Reuse first**: an existing `.venv/`, `venv/` or `node_modules/` in the project.
- **Python**: `python3 -m venv .venv` then `.venv/bin/pip install -r requirements.txt`. If `venv` is unavailable (e.g. Debian/Ubuntu without `python3-venv`), use `uv venv .venv && uv pip install -p .venv -r requirements.txt`. Windows paths: `.venv\Scripts\python`.
- **Node**: `npm ci` when a lockfile exists (does not rewrite it); `npm install` only without a lockfile.
- Other stacks: the stack's standard local install (`bundle install --path vendor`, `go build`, `mvn -q package`).
- These folders are build artifacts: confirm they are git-ignored; never commit them.

## 2. Ports and processes
- Find a free port before booting; if the default is busy, pass another through `PORT` (after the refactor the config reads it). For the **original** app with a hardcoded port that is busy, do not edit the original to measure it: record "baseline skipped: port busy" and rely on static comparison, or use a runtime override that does not touch files.
- Start the app in the background, keep its PID, write its output to a log in the system temp dir, and wait until the port answers (poll up to ~30 s).
- Flask in debug mode spawns a reloader child: start it with debug off (`FLASK_DEBUG=0`) or kill the whole process group you created.
- Always stop the processes you started, even on failure. Never kill anything else.

## 3. Fresh state
- Delete the database files the app creates (SQLite file, `instance/`), or use a temp DB path via env var, before each run, so baseline and after-run start from the same data.
- If the project has a seed script, run it before booting (both runs). If seeding happens at boot, just boot.
- In-memory databases reset on restart.

## 4. Requests — one per route
From the Phase 1 route inventory, build an ordered list:
- `GET` routes: call them directly; for `/<id>` use an id that exists in the seed and one that does not (404).
- `POST/PUT/PATCH`: send a minimal **valid** body derived from the validation code (required fields, allowed values). Add one invalid body per route when cheap (missing field → expect 4xx).
- `DELETE`: run last for each resource, on an id created during the run.
- Destructive admin routes (reset, raw query): call them **last**.

### 4.1 Authenticated calls (after T-13)
The original has no authentication, so the baseline is captured without tokens. After the refactor:
- log in with seed accounts — one per role the policy uses (e.g. an admin and a regular user) — and keep their tokens; a project without a role column needs `ADMIN_EMAILS` set for the run;
- replay the whole baseline list with the token of a role allowed on each route (an admin token usually covers all of them): every response must match the baseline;
- add probes per protected route: no token → 401; a forged token (e.g. the original fake value, or a valid token with one character changed) → 401; a lower role on an elevated route, or another user on an owner route → 403;
- public routes must still answer without a token.
Use `curl -s -o body -w '%{http_code}'` or a short script in the stack's language. Keep the same order in both runs: ids then match.

## 5. Comparison
For each request compare status code and response **shape** (JSON keys and types, envelope, plain-text vs JSON). Values that legitimately change between runs: timestamps, random tokens, generated secrets.
- **Same** → ✓.
- **Different but listed in `mvc-guidelines.md` §5** (security-driven, e.g. 401/403 probes, `token` field in the login response) → ✓, and list it in `## Contract Changes`.
- **Anything else** → regression: fix and rerun until it matches.

Also check:
- boot log has no traceback and no new warnings from project code (run once with `python -W default` / `node --pending-deprecation`);
- the process is still alive after the whole request list (a crash mid-run is a failure, even if earlier requests passed);
- `git status` shows only intended changes (no DB files, caches or dependency folders tracked).

## 6. What "responds correctly" means
- Every route from the inventory is still registered (no 404/405 where there was none).
- Success paths: same status and same shape.
- Error paths: same status, or a 4xx where the original crashed or returned 500 for bad input.
- Report `<n>/<N> routes match the baseline` in the Phase 3 summary, and print the list of mismatches if any.
