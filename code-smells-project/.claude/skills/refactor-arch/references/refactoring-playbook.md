# Refactoring playbook (Phase 3)

Concrete transformations, each with before/after in Python and JavaScript. Adapt names to the project; the examples use a fictional domain. Apply in the layer order of SKILL.md 3.2 and re-run the app after each big step.

| Id | Transformation | Fixes |
|---|---|---|
| T-01 | Parameterized queries | AP-01 |
| T-02 | Config module + environment variables | AP-02, AP-08 |
| T-03 | Split a god module into model + controller + routes per domain | AP-04 |
| T-04 | Thin controller: rules move to a service/model | AP-06, AP-15 |
| T-05 | Global state → factory + dependency injection | AP-07 |
| T-06 | Central error handler + domain errors | AP-13 |
| T-07 | N+1 → JOIN / aggregation / eager loading | AP-10 |
| T-08 | Real password hashing + serializer without sensitive fields | AP-03 |
| T-09 | Transaction around multi-step writes (callbacks → async/await) | AP-09 |
| T-10 | One validator and one serializer per entity | AP-11, AP-12 |
| T-11 | Replace deprecated APIs | AP-14 |
| T-12 | Named constants, logger, naming and dead-code cleanup | AP-16..AP-19 |
| T-13 | Token authentication with role check (`require_auth`) | AP-05, AP-20 |

---

## T-01 — Parameterized queries
**When**: any SQL built with concatenation/interpolation. **Check after**: input with quotes (`O'Brien`) works; `' OR '1'='1` no longer bypasses anything.

Python — before:
```python
cursor.execute("SELECT * FROM books WHERE id = " + str(book_id))
cursor.execute(f"SELECT * FROM members WHERE email = '{email}' AND pin = '{pin}'")
```
Python — after:
```python
cursor.execute("SELECT * FROM books WHERE id = ?", (book_id,))
cursor.execute("SELECT * FROM members WHERE email = ?", (email,))  # then verify the hash in code (T-08)
```
JavaScript — before:
```js
db.get(`SELECT * FROM books WHERE id = ${req.params.id}`, cb);
```
JavaScript — after:
```js
db.get('SELECT * FROM books WHERE id = ?', [req.params.id], cb);
```
Dynamic filters: build the WHERE clause from fixed fragments and push values to the params list (`clauses.append("price >= ?"); params.append(min_price)`).

## T-02 — Config module + environment variables
**When**: secrets, debug, host, port, DB path as literals. **Check after**: app boots with no env vars set (same defaults as before for port/DB); no secret literal left (`grep -i secret`).

Python — before:
```python
app.config["SECRET_KEY"] = "library-secret-2023"
app.run(host="0.0.0.0", port=5000, debug=True)
```
Python — after (`config.py`):
```python
import os, secrets, logging

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "library.db")

if "SECRET_KEY" not in os.environ:
    logging.getLogger(__name__).warning("SECRET_KEY not set; using a random key for this run")
```
```python
# app.py
app.config.from_object(Config)
app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
```
JavaScript — before:
```js
const config = { port: 3000, mailPass: 'mail-pass-2023', gatewayKey: 'pk_live_abc' };
```
JavaScript — after (`src/config/index.js`):
```js
const crypto = require('crypto');
module.exports = Object.freeze({
  port: Number(process.env.PORT) || 3000,
  mailPass: process.env.MAIL_PASS || '',
  gatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  sessionSecret: process.env.SESSION_SECRET || crypto.randomBytes(32).toString('hex'),
});
```
Keep the bind host the original used if clients depend on it, but debug must default to off.

## T-03 — Split a god module per domain
**When**: AP-04. **Check after**: every route still registered (compare the route inventory); old file deleted.

Python — before (`library.py`, 400 lines):
```python
@app.route("/books")
def list_books():
    rows = get_db().execute("SELECT * FROM books").fetchall()
    return jsonify([dict(r) for r in rows])
# ... members, loans, reports in the same file
```
Python — after:
```python
# models/book_model.py
def find_all(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM books").fetchall()]

# controllers/book_controller.py
def list_books():
    return jsonify(book_model.find_all(get_db())), 200

# routes/book_routes.py
book_bp = Blueprint("books", __name__)
book_bp.add_url_rule("/books", view_func=book_controller.list_books, methods=["GET"])
```
JavaScript — before:
```js
class AppManager { setupRoutes(app) { app.get('/books', (req, res) => { this.db.all('SELECT * FROM books', (e, r) => res.json(r)); }); /* ... */ } }
```
JavaScript — after:
```js
// src/models/bookModel.js
const findAll = (db) => db.all('SELECT * FROM books');          // promise wrapper, see T-09
// src/controllers/bookController.js
const list = ({ db }) => async (req, res) => res.json(await bookModel.findAll(db));
// src/routes/bookRoutes.js
router.get('/books', asyncHandler(bookController.list(deps)));
```

## T-04 — Thin controller, rules in a service/model
**When**: AP-06 / AP-15. **Check after**: controller has no SQL and no business literals; service unit-testable without HTTP.

Python — before:
```python
def create_loan():
    data = request.get_json()
    book = db.execute("SELECT * FROM books WHERE id = ?", (data["book_id"],)).fetchone()
    if book["stock"] < 1:
        return jsonify({"error": "unavailable"}), 400
    fee = 0 if data["days"] <= 14 else (data["days"] - 14) * 0.75
    db.execute("INSERT INTO loans ...", (...)); db.commit()
    return jsonify({"fee": fee}), 201
```
Python — after:
```python
# services/loan_service.py
def create_loan(conn, book_id, days):
    book = book_model.find_by_id(conn, book_id)
    if book is None or book["stock"] < 1:
        raise ValidationError("unavailable")
    fee = late_fee(days)                       # rule with named constants
    return loan_model.insert(conn, book_id, days, fee)

# controllers/loan_controller.py
def create_loan():
    data = validate_loan(request.get_json(silent=True))
    loan = loan_service.create_loan(get_db(), data["book_id"], data["days"])
    return jsonify({"fee": loan["fee"]}), 201
```
JavaScript — before:
```js
app.post('/loans', (req, res) => { /* 40 lines: queries, fee rule, inserts */ });
```
JavaScript — after:
```js
// src/services/loanService.js
async function createLoan(db, { bookId, days }) { /* rule + model calls */ }
// src/controllers/loanController.js
const create = (deps) => async (req, res) => {
  const input = validateLoan(req.body);
  res.status(201).json(await loanService.createLoan(deps.db, input));
};
```

## T-05 — Global state → factory + injection
**When**: AP-07. **Check after**: no module-level reassignment; tests could pass a different DB.

Python — before:
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("library.db", check_same_thread=False)
    return db_connection
```
Python — after (connection per request, Flask `g`):
```python
from flask import g, current_app
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def create_app(config=Config):
    app = Flask(__name__); app.config.from_object(config)
    app.teardown_appcontext(close_db)
    register_routes(app); register_error_handlers(app)
    return app
```
JavaScript — before:
```js
class AppManager { constructor() { this.db = new sqlite3.Database(':memory:'); } }
let cache = {};               // grows forever, imported everywhere
```
JavaScript — after:
```js
// src/app.js (composition root)
const db = createConnection(config.dbPath);
const models = makeModels(db);
const services = makeServices({ models, db });
app.use('/api', makeRoutes(makeControllers({ services })));
```

## T-06 — Central error handler + domain errors
**When**: AP-13. **Check after**: no `str(e)` in responses; bad input returns 4xx JSON; unexpected errors return a generic 500 and are logged.

Python — before:
```python
def get_book(id):
    try:
        ...
    except Exception as e:
        return jsonify({"error": str(e)}), 500
```
Python — after:
```python
# utils/errors.py
class AppError(Exception):
    status = 400
    def __init__(self, message, status=None):
        super().__init__(message); self.message = message; self.status = status or self.status
class NotFoundError(AppError): status = 404

# middlewares/error_handler.py
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def app_error(e): return jsonify({"error": e.message}), e.status
    @app.errorhandler(Exception)
    def unexpected(e):
        if isinstance(e, HTTPException): return e
        app.logger.exception("unhandled error")
        return jsonify({"error": "Internal server error"}), 500
```
Keep the project's error key (`"erro"` vs `"error"`) and envelope so responses do not change shape.

JavaScript — before:
```js
db.get(sql, [id], (err, row) => { if (err) return res.status(404).send('not found'); /* ... */ });
```
JavaScript — after:
```js
// src/utils/asyncHandler.js
module.exports = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
// src/middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  if (err.status) return res.status(err.status).send(err.publicBody ?? err.message);
  console.error(err);                       // or the project logger
  res.status(500).json({ error: 'Internal server error' });
};
// app.js: app.use(errorHandler) after all routes
```

## T-07 — N+1 → JOIN / aggregation / eager loading
**When**: AP-10. **Check after**: same response body (order included) with one or two queries.

Python (raw SQL) — before:
```python
for order in conn.execute("SELECT * FROM orders").fetchall():
    items = conn.execute("SELECT * FROM items WHERE order_id = ?", (order["id"],)).fetchall()
```
Python — after:
```python
rows = conn.execute("""SELECT o.id AS order_id, o.status, i.product_id, i.qty, p.name
                       FROM orders o LEFT JOIN items i ON i.order_id = o.id
                       LEFT JOIN products p ON p.id = i.product_id ORDER BY o.id, i.id""").fetchall()
orders = group_rows(rows)   # build the same nested structure in memory
```
Python (SQLAlchemy) — after:
```python
tasks = db.session.execute(db.select(Task).options(joinedload(Task.user))).scalars().all()
counts = dict(db.session.execute(db.select(Task.status, func.count()).group_by(Task.status)).all())
```
JavaScript — before:
```js
db.all('SELECT * FROM courses', (e, courses) => courses.forEach(c =>
  db.all('SELECT * FROM enrollments WHERE course_id = ?', [c.id], (e2, enr) => { /* counter++ */ })));
```
JavaScript — after:
```js
const rows = await all(db, `SELECT c.id, c.title, e.id AS enrollment_id, u.name, p.amount, p.status
  FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id LEFT JOIN payments p ON p.enrollment_id = e.id ORDER BY c.id`);
const report = groupByCourse(rows);
```

## T-08 — Real password hashing + safe serializer
**When**: AP-03. **Check after**: no password/hash in any response; login still works with seed users (re-seed with the new hash).

Python — before:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
def to_dict(self): return {"id": self.id, "email": self.email, "password": self.password}
```
Python — after (werkzeug ships with Flask, no new dependency):
```python
from werkzeug.security import generate_password_hash, check_password_hash
def set_password(self, pwd): self.password = generate_password_hash(pwd)
def check_password(self, pwd): return check_password_hash(self.password, pwd)
def to_dict(self): return {"id": self.id, "email": self.email}
```
JavaScript — before:
```js
const hash = Buffer.from(pwd).toString('base64').substring(0, 10);
```
JavaScript — after (Node built-in `crypto`):
```js
const crypto = require('crypto');
function hashPassword(pwd) {
  const salt = crypto.randomBytes(16).toString('hex');
  return `${salt}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`;
}
function verifyPassword(pwd, stored) {
  const [salt, key] = stored.split(':');
  return crypto.timingSafeEqual(Buffer.from(key, 'hex'), crypto.scryptSync(pwd, salt, 64));
}
```
Logs: never log card numbers, secrets or tokens; mask them (`****1234`).

## T-09 — Transactions around multi-step writes
**When**: AP-09. **Check after**: a failure in the last step leaves no partial rows; side effects happen after validation.

Python — before:
```python
cur.execute("INSERT INTO orders ..."); order_id = cur.lastrowid
for it in items:
    cur.execute("INSERT INTO order_items ..."); cur.execute("UPDATE products SET stock = stock - ? ...")
conn.commit()
```
Python — after:
```python
with conn:                                   # commits on success, rolls back on exception
    order_id = order_model.insert(conn, user_id, total)
    for it in items:
        order_model.insert_item(conn, order_id, it)
        product_model.decrement_stock(conn, it["product_id"], it["qty"])
```
JavaScript — before (callback hell):
```js
db.run('INSERT INTO users ...', [], function () { db.run('INSERT INTO enrollments ...', [], function () {
  db.run('INSERT INTO payments ...', [], () => res.send('ok')); }); });
```
JavaScript — after:
```js
const run = (db, sql, p = []) => new Promise((ok, ko) => db.run(sql, p, function (e) { e ? ko(e) : ok(this); }));
async function inTransaction(db, fn) {
  await run(db, 'BEGIN');
  try { const r = await fn(); await run(db, 'COMMIT'); return r; }
  catch (e) { await run(db, 'ROLLBACK'); throw e; }
}
await inTransaction(db, async () => {
  const user = await run(db, 'INSERT INTO users ...', [...]);
  const enr = await run(db, 'INSERT INTO enrollments ...', [user.lastID, courseId]);
  await run(db, 'INSERT INTO payments ...', [enr.lastID, amount, status]);
});
```
`this.lastID` requires a `function` callback, not an arrow function.

## T-10 — One validator and one serializer per entity
**When**: AP-11 / AP-12. **Check after**: create and update share the validator; invalid types return 400, not 500.

Python — before:
```python
def create():  # and the same 15 lines again in update()
    if not data.get("title"): return jsonify({"error": "title required"}), 400
    if data["priority"] < 1 or data["priority"] > 5: ...
```
Python — after:
```python
# utils/validators.py
def validate_task(data, partial=False):
    if not isinstance(data, dict):
        raise ValidationError("Invalid data")
    if not partial or "priority" in data:
        p = data.get("priority", DEFAULT_PRIORITY)
        if not isinstance(p, int) or not MIN_PRIORITY <= p <= MAX_PRIORITY:
            raise ValidationError("Priority must be between 1 and 5")
    return data
```
Keep the original error messages and status codes for cases that already returned 4xx.

JavaScript — before:
```js
if (!u || !e || !p || !cid) return res.status(400).send('Bad Request');
if (cc.startsWith('4')) { /* crashes if cc is a number */ }
```
JavaScript — after:
```js
function validateCheckout(body) {
  const { usr, eml, pwd, c_id, card } = body || {};
  if (!usr || !eml || !pwd || !c_id || !card) throw new HttpError(400, 'Bad Request');
  return { name: usr, email: eml, password: pwd, courseId: c_id, card: String(card) };
}
```

## T-11 — Replace deprecated APIs
**When**: AP-14. **Check after**: run with warnings on (`python -W default`, `node --pending-deprecation`) — no deprecation warnings from project code; date outputs unchanged.

Python — before:
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
task = Task.query.get(task_id)
```
Python — after:
```python
# utils/time.py — naive UTC keeps comparisons and stored/serialized values identical
def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utc_now)
task = db.session.get(Task, task_id)
```
Do **not** switch naive columns to aware datetimes in the same refactor: comparing aware with naive raises `TypeError` and the string format of dates in responses changes.

JavaScript — before:
```js
const bodyParser = require('body-parser'); app.use(bodyParser.json());
const b = new Buffer(str);
```
JavaScript — after:
```js
app.use(express.json());
const b = Buffer.from(str);
```
Deprecated **transitive** packages in a lockfile are fixed by upgrading the direct dependency that pulls them; that is a version bump → report and defer unless the user asked for upgrades.

## T-12 — Constants, logger, naming, dead code
**When**: AP-16..AP-19. **Check after**: no unused imports; magic values named once; no `print`/`console.log` for events.

Python — before:
```python
if total > 10000: discount = total * 0.1
print("order created " + str(id))
```
Python — after:
```python
DISCOUNT_TIERS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))   # utils/constants.py
logger = logging.getLogger(__name__)
logger.info("order created id=%s", order_id)
```
JavaScript — before:
```js
const u = req.body.usr; if (status === "PAID") { console.log('paid'); }
```
JavaScript — after:
```js
const PaymentStatus = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
const { usr: userName } = req.body;
if (status === PaymentStatus.PAID) logger.info('payment approved');
```
Remove imports, functions and dependencies that are never used (check with grep before deleting).

## T-13 — Token authentication with role check
**When**: AP-20 (missing/fake authentication) and AP-05 (dangerous endpoints). Applies to every route outside the public set of `mvc-guidelines.md` §5.1. Never deferred. **Check after**: without a token a protected route answers 401; with a token whose role is not allowed, 403; with a token of an allowed role, exactly the baseline response. A fake or forged token is rejected.

Pieces (no new dependency — Flask ships `itsdangerous`; Node ships `crypto`; use `jsonwebtoken`/`PyJWT` only if already declared):
1. **Config**: `SECRET_KEY` from the environment (random at boot with a warning when unset, as in T-02) and `TOKEN_TTL_SECONDS` (default 3600).
2. **Token service**: `issue(user)` signs `{sub: user id, role}` with an expiry; `verify(token)` returns the claims or `None` (bad signature, expired, malformed).
3. **Login**: check the password with the model's hash check (T-08), then return the token. Keep the existing response fields; add `token`, or replace the fake value in the field that already exists. No login in the API → add `POST <prefix>/login` with the credential fields the users table already stores.
4. **Guard** `require_auth(*roles)`: reads `Authorization: Bearer <token>` → 401 when missing/invalid; 403 when `roles` is given and the claim's role is not in it; otherwise exposes the user (`g.current_user` / `req.user`). It reloads the user by id when accounts can be deleted, so a deleted user's token stops working.
5. **Ownership** `ensure_owner_or_role(owner_id, *roles)` for per-user resources (raise a domain `ForbiddenError` mapped to 403 by the T-06 handler).
6. **Route table**: apply the guard where routes are registered, so the routes layer shows the access policy at a glance.
7. **Role source**: the existing column (`role`, `tipo`, `is_admin`). If the users table has none, derive it at login from `ADMIN_EMAILS` (comma-separated, config) — no schema change; unset → nobody is admin and admin routes answer 403 (disabled by default).
8. **Sign-up / update**: ignore role fields from callers who are not admins.
9. **Error body**: use the project's error envelope (`{"erro": ...}`, `{"error": ...}`, or plain text if the API answers errors in text).
10. **Dangerous endpoints (AP-05)**: `require_auth("admin")`; a raw-SQL endpoint runs on a read-only connection (`sqlite3.connect("file:<path>?mode=ro", uri=True)` or `PRAGMA query_only = ON`) and rejects multiple statements.

Python — before:
```python
@app.route("/loans", methods=["GET"])
def list_loans(): ...                       # anyone lists everything
def login():
    ...
    return jsonify({"user": user, "token": "fake-token-" + str(user.id)})
```
Python — after:
```python
# services/token_service.py
from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer   # SignatureExpired subclasses BadSignature

def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth-token")

def issue_token(user_id, role):
    return _serializer().dumps({"sub": user_id, "role": role})

def verify_token(token):
    try:
        return _serializer().loads(token, max_age=current_app.config["TOKEN_TTL_SECONDS"])
    except BadSignature:
        return None

# middlewares/auth.py
from functools import wraps
from flask import g, jsonify, request

def require_auth(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            claims = verify_token(header[7:]) if header.startswith("Bearer ") else None
            if claims is None or user_model.find_by_id(claims["sub"]) is None:
                return jsonify({"error": "Authentication required"}), 401
            if roles and claims["role"] not in roles:
                return jsonify({"error": "Forbidden"}), 403
            g.current_user = claims
            return view(*args, **kwargs)
        return wrapper
    return decorator

def ensure_owner_or_role(owner_id, *roles):
    if g.current_user["sub"] != owner_id and g.current_user["role"] not in roles:
        raise ForbiddenError("Forbidden")

# controllers/auth_controller.py
def login():
    data = request.get_json(silent=True) or {}
    user = user_model.find_by_email(data.get("email", ""))
    if not user or not user_model.check_password(user, data.get("password", "")):
        return jsonify({"error": "Invalid credentials"}), 401
    return jsonify({"user": serialize_user(user), "token": issue_token(user["id"], user["role"])}), 200

# routes/loan_routes.py
bp.add_url_rule("/loans", view_func=require_auth("admin")(loan_controller.list_all), methods=["GET"])
bp.add_url_rule("/loans/<int:loan_id>", view_func=require_auth()(loan_controller.get), methods=["GET"])
```
JavaScript — after:
```js
// services/tokenService.js
const crypto = require('crypto');
module.exports = (config) => {
  const sign = (data) => crypto.createHmac('sha256', config.secretKey).update(data).digest('base64url');
  return {
    issue(user) {
      const exp = Date.now() + config.tokenTtlSeconds * 1000;
      const payload = Buffer.from(JSON.stringify({ sub: user.id, role: user.role, exp })).toString('base64url');
      return `${payload}.${sign(payload)}`;
    },
    verify(token) {
      const [payload, sig] = String(token || '').split('.');
      if (!payload || !sig) return null;
      const expected = Buffer.from(sign(payload));
      const given = Buffer.from(sig);
      if (given.length !== expected.length || !crypto.timingSafeEqual(given, expected)) return null;
      try {
        const claims = JSON.parse(Buffer.from(payload, 'base64url').toString());
        return claims.exp > Date.now() ? claims : null;
      } catch { return null; }
    },
  };
};

// middlewares/auth.js
module.exports = (tokens) => (...roles) => (req, res, next) => {
  const [scheme, token] = (req.get('Authorization') || '').split(' ');
  const claims = scheme === 'Bearer' ? tokens.verify(token) : null;
  if (!claims) return res.status(401).json({ error: 'Authentication required' });
  if (roles.length && !roles.includes(claims.role)) return res.status(403).json({ error: 'Forbidden' });
  req.user = claims;
  next();
};

// routes/loanRoutes.js
router.get('/admin/loans-report', requireAuth('admin'), reportController.show);
router.delete('/members/:id', requireAuth('admin'), memberController.remove);
```
A project with no users at all (nothing to log in with) uses the same guard with a static token per role read from the environment (`ADMIN_TOKEN`), compared with `hmac.compare_digest` / `crypto.timingSafeEqual`; unset → the routes answer 403.
