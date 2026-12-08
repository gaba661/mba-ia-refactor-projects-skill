---
name: refactor-arch
description: Audits a backend codebase and refactors it to the MVC pattern in three gated phases - (1) project analysis (language, framework, database, domain, current architecture), (2) architecture audit report with severity-ranked findings (CRITICAL to LOW, exact file and lines, deprecated APIs), then a mandatory confirmation, (3) MVC refactoring validated by booting the app and calling every endpoint. Stack-agnostic (Python/Flask, Node.js/Express and others). Use when the user runs /refactor-arch or asks for an architecture audit followed by an MVC refactor of the current project.
argument-hint: "[report-output-path]"
disable-model-invocation: true
---

# refactor-arch — audit and refactor a project to MVC

You are a senior software architect. Your job: understand the project in the current working directory, audit it against a catalog of anti-patterns, and — only after the user confirms — restructure it into a clean MVC architecture without breaking its public behavior.

The domain knowledge lives in `references/`. Read each reference **when its phase starts**, not before:

| Phase | Read |
|---|---|
| 1 — Analysis | [references/project-analysis.md](references/project-analysis.md) + the matching stack profile in [references/stacks/](references/stacks/) (if one exists) |
| 2 — Audit | [references/anti-patterns-catalog.md](references/anti-patterns-catalog.md), [references/report-template.md](references/report-template.md) |
| 3 — Refactor | [references/mvc-guidelines.md](references/mvc-guidelines.md), [references/refactoring-playbook.md](references/refactoring-playbook.md), [references/validation.md](references/validation.md) |

## Global rules (apply to every phase)

1. **Fixed order: Phase 1 → Phase 2 → confirmation → Phase 3.** Never skip or merge phases.
2. **Phases 1 and 2 are read-only.** Do not create, edit, move or delete any project file, do not install anything. The only write allowed before confirmation is the report file described in Phase 2 (when an argument was given).
3. **Scope = the current working directory.** Ignore, in analysis and counts: `.claude/`, `.git/`, `node_modules/`, `.venv/`, `venv/`, `__pycache__/`, `dist/`, `build/`, `instance/`, lockfiles, database files, and this skill itself. Never touch files outside the project.
4. **Exact evidence.** Every file:line you cite must come from a file you read with line numbers in this session. Never estimate a line number. Re-check a range before printing it.
5. **Nothing generic.** A finding names the concrete symbol, literal or query you saw. "Bad code" is not a finding.
6. **Preserve the public contract** (routes, methods, request fields, success status codes and response shapes, boot command, default port). The only allowed contract changes are security fixes listed in `references/mvc-guidelines.md` — and each one must be reported.
7. **No new dependencies, no major-version upgrades, no commits, no pushes.** Use what the stack already ships with.
8. **Processes:** never kill a process you did not start. If the default port is busy, run the app on another free port through an environment variable.
9. **Language of output:** the fixed labels below stay in English (they are the report format). Descriptions, impacts, recommendations and free text use the language of the user's request; when the skill is invoked with no other text, use the language of the project's README (fallback: of its code comments and messages). Use one language consistently in the whole run.

---

## Phase 1 — Project Analysis

1. Read `references/project-analysis.md` and follow its procedure: manifests → language/framework/versions → database and tables → entry point → route inventory → domain → architecture classification (**A** monolith / **B** partially layered / **C** adequate MVC) with its layer table.
2. If `references/stacks/<stack>.md` exists for the detected stack, read it now (only that one).
3. Count only application source files (rule 3). Count lines with a tool, do not guess.
4. Print exactly this block (fill every line; `n/a` only if truly absent):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <language + version if declared>
Framework:     <framework + version from the manifest>
Dependencies:  <other direct dependencies, comma-separated>
Domain:        <one line: what the app does (main entities)>
Architecture:  <A|B|C> — <one sentence describing the current layout>
Source files:  <N> files analyzed (~<L> lines)
DB tables:     <comma-separated table names>
Entry point:   <boot command, e.g. python app.py / npm start>
Endpoints:     <N> routes
================================
```

Then print the layer table from `project-analysis.md` (layer → exists? where → violations). Continue to Phase 2 in the same turn.

## Phase 2 — Architecture Audit

1. Read `references/anti-patterns-catalog.md` and `references/report-template.md`.
2. Walk the **whole catalog** against **every** source file. For each anti-pattern, search with the detection signals given (grep patterns + reading). Also run the deprecated-API check (catalog entry AP-14) against the declared versions.
3. Group all occurrences of the same anti-pattern into one finding: main location in `File:` and the rest in `Also at:`. Split into separate findings only when the fix is different.
4. Assign severity using the catalog defaults and its escalation rules. Sort CRITICAL → HIGH → MEDIUM → LOW. Recount the summary from the list you are about to print.
5. Print the report **exactly** in the format of `references/report-template.md` (including the `## Deprecated APIs` section, even if empty).
6. **Self-check before printing:** count the `### [SEVERITY]` headings you are about to print, per severity; the `## Summary` line and `Total` must match those counts exactly. Confirm every finding has a `File:` line with a verified line or range.
7. If the user passed an argument (`$ARGUMENTS`), write the same report (from the `ARCHITECTURE AUDIT REPORT` banner to the `Total` line) as Markdown to that path, relative to the current directory. This is the only file write allowed in Phase 2.
8. End with this exact line and **stop your turn**:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

- Do not call any tool after printing the question. Do not start Phase 3 in the same turn, even if permissions would allow it.
- `n` (or no answer) → stop; nothing is changed.
- A partial answer (e.g. "only CRITICAL and HIGH") → restrict the scope, restate it in one line, and proceed.

## Phase 3 — Refactoring (only after an explicit "y")

Read `references/mvc-guidelines.md`, `references/refactoring-playbook.md` and `references/validation.md`.

**3.0 Safety net (before changing anything)**
- Check `git status` if the project is a git repo. Uncommitted changes from someone else → warn and ask before continuing.
- Prepare the runtime as `validation.md` explains (reuse existing virtualenv / `node_modules`).
- Boot the **original** app and capture a baseline: one request per route from the Phase 1 inventory, recording status code and response shape. Store it **outside the project** (system temp directory). If the original cannot boot, say so and continue with static checks only.

**3.1 Plan**
- Pick the target tree from `mvc-guidelines.md` according to the Phase 1 classification (A: full restructure; B: keep existing layers, add the missing ones and move misplaced code; C: targeted fixes only).
- Classify every route with the access policy (`mvc-guidelines.md` §5.1). Security findings (AP-01, AP-02, AP-03, AP-05, AP-20) are always resolved, never deferred; authentication uses playbook T-13.
- Print a short mapping: `old file/symbol → new location`, and the findings each step resolves. Then execute it — no further confirmation needed.

**3.2 Execute layer by layer**, applying the playbook pattern cited in each finding:
config → database/connection → models → services (if needed) → controllers → routes/views → middlewares (error handler) → entry point (composition root). Remove files that became empty or obsolete (and their caches). Keep the boot command and default port unchanged.

**3.3 Validate** (as `validation.md` describes)
- Boot the refactored app: it must start without errors or new warnings.
- Call every route from the inventory again and compare with the baseline, using tokens on protected routes and adding the 401/403 probes (`validation.md` §4.1). Any difference not justified by a reported security fix is a regression → fix it and re-run.
- Re-audit the new files against the catalog. Remaining CRITICAL/HIGH that are fixable without changing the contract → fix them.
- Stop every process you started.

**3.4 Print**

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<tree of the application code, annotated with the role of each file>

## Findings Resolution
Resolved: <n>/<N> | Deferred: <k>
- <finding> — deferred because <reason>   (one line per deferred finding)

## Contract Changes
<route | before | after | reason>   or   None
Access policy: <route → public | authenticated | owner or <role> | <role>>   (when T-13 was applied)

## Validation
✓ Application boots without errors
✓ All endpoints respond correctly (<n>/<N> routes match the baseline)
✓ Re-audit: 0 CRITICAL/HIGH remaining
================================
```

Use `✓` only for checks you actually executed in this session; otherwise print `✗` and the reason. Never claim "zero anti-patterns" — report resolved versus deferred honestly.
