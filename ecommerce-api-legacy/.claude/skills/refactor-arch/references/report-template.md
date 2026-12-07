# Audit report template (Phase 2)

## Rules
- Print the report exactly in the structure below. Labels stay in English.
- **One finding per anti-pattern occurrence group**: main location in `File:`; other locations of the same problem in `Also at:` (comma-separated `file:line` or `file:start-end`). Split only when the fix differs.
- `File:` always has a path relative to the project root and a line or an inclusive range that you verified (`models.py:28` or `models.py:47-50`). Never a bare file name.
- Order: all CRITICAL, then HIGH, then MEDIUM, then LOW. Inside a severity, the most impactful first.
- Title = catalog name (you may add a short qualifier: `SQL Injection`, `Hardcoded Credentials`, `God Class / God Method`).
- `Recommendation:` ends with the playbook pattern id (`→ T-01`).
- `## Summary` counts must equal the findings printed; `Total` = sum.
- `## Deprecated APIs` is always present: a table, or `None found (checked: <what>)`.
- `Files:` uses the Phase 1 numbers.
- If an argument was passed to the skill, save this block (banner to `Total` line) as Markdown to that path. Wrap it in a fenced block only if the user asks; by default write it as plain Markdown so headings render.

## Structure

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <folder name>
Stack:   <Language> + <Framework version>
Files:   <N> analyzed | ~<L> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <Anti-pattern name>
File: <path>:<line or start-end>
Also at: <path>:<lines>, <path>:<lines>
Description: <what exactly is wrong, naming the symbol/literal/query>
Impact: <concrete consequence: what an attacker/maintainer/user suffers>
Recommendation: <the fix in one or two sentences> → T-nn

### [HIGH] ...

### [MEDIUM] ...

### [LOW] ...

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| <call> | <path>:<lines> | <replacement> (<since>) |

================================
Total: <n> findings
================================
```

## Filled example (fictional project — do not copy its content)

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: library-api
Stack:   Python + Flask 2.3.2
Files:   5 analyzed | ~620 lines of code

## Summary
CRITICAL: 2 | HIGH: 2 | MEDIUM: 3 | LOW: 2

## Findings

### [CRITICAL] SQL Injection
File: library.py:41-43
Also at: library.py:77, library.py:102-104
Description: search_books builds "SELECT * FROM books WHERE title LIKE '%" + term + "%'" with the raw query-string value.
Impact: any client can read or drop every table (e.g. term = "%' UNION SELECT password FROM members --").
Recommendation: use placeholders with a parameter tuple in every query → T-01

### [CRITICAL] Hardcoded Credentials
File: settings.py:3
Description: MAIL_PASSWORD = 'library2023' committed in source.
Impact: credential leaked to everyone with repository access.
Recommendation: read from environment in a config module, no literal fallback → T-02

### [HIGH] Business Logic in Route Handlers
File: library.py:120-188
Description: the /loans POST handler computes late fees, checks stock and writes three tables inline.
Impact: rules cannot be tested without HTTP; any change touches SQL and routing at once.
Recommendation: move the flow to LoanService and keep the controller thin → T-04

### [HIGH] Global Mutable State
File: db.py:5-9
Description: a module-level connection `conn = sqlite3.connect(..., check_same_thread=False)` shared by all requests.
Impact: race conditions between threads; impossible to replace in tests.
Recommendation: open a connection per request from an app factory → T-05

### [MEDIUM] N+1 Queries
File: library.py:60-71
Description: for each loan, a separate SELECT fetches the member and another fetches the book.
Impact: 1 + 2N queries per request.
Recommendation: single JOIN query → T-07

### [MEDIUM] Missing Input Validation
File: library.py:125
Description: request.get_json()["days"] used without checking presence or type.
Impact: malformed body returns 500 instead of 400.
Recommendation: validate in one validator used by create and update → T-10

### [MEDIUM] Deprecated API
File: models.py:18
Also at: library.py:133
Description: datetime.utcnow() is deprecated since Python 3.12.
Impact: DeprecationWarning today, removal in a future version.
Recommendation: use a utc_now() helper based on datetime.now(timezone.utc) → T-11

### [LOW] Magic Numbers
File: library.py:150
Description: late fee 0.75 and grace period 3 hardcoded in the rule.
Impact: rule hidden in literals, duplicated when reused.
Recommendation: named constants in the domain module → T-12

### [LOW] print Used as Logging
File: library.py:88
Also at: library.py:131, library.py:190
Description: print() for business events.
Impact: no levels or destination; noise in production.
Recommendation: module logger → T-12

## Deprecated APIs
| API | Where | Modern replacement |
|---|---|---|
| datetime.utcnow() | models.py:18, library.py:133 | datetime.now(timezone.utc) (Python 3.12) |

================================
Total: 9 findings
================================
```
