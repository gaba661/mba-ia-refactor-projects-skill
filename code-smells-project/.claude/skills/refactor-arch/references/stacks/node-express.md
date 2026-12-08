# Stack profile — Node.js / Express

Load only when Phase 1 detects Express. The generic references still apply; this file adds idioms and pitfalls.

## Detection
- `express` in `package.json` dependencies; `require('express')` or `import express from 'express'`.
- Module system: `"type": "module"` → ESM (`import`); otherwise CommonJS (`require`). Keep the one the project uses.
- DB: `sqlite3`, `better-sqlite3`, `pg`, `mysql2`, `mongoose`, `sequelize`, `prisma`. Tables from `CREATE TABLE` strings, models or migrations. `':memory:'` = in-memory DB recreated at every boot (seed runs at boot).
- Routes: `app.<method>(path, ...)`, `router.<method>(...)`, mounted with `app.use(prefix, router)`.
- Entry point: `scripts.start` (e.g. `node src/app.js`) or `main`.

## Install and boot
```
npm ci            # npm install only if there is no lockfile
PORT=<free port> npm start
```

## Idiomatic MVC tree (keep `src/` if the project uses it)
```
src/
├── config/index.js              # Object.freeze({ port: Number(process.env.PORT) || <original>, ... })
├── database/connection.js       # createConnection(), promise helpers (run/get/all), transaction helper
├── database/schema.js           # CREATE TABLE + seed (if the original seeded at boot)
├── models/<entity>Model.js      # SQL for one entity, receives db
├── services/<flow>Service.js    # cross-entity flows (checkout, reports) with transactions
├── controllers/<resource>Controller.js   # factories: (deps) => async (req, res) => {...}
├── routes/index.js              # express.Router(); same paths as before
├── middlewares/errorHandler.js  # (err, req, res, next) — registered after routes
├── utils/{asyncHandler,password,constants,logger}.js
└── app.js                       # composition root: config → db → models → services → controllers → routes → listen
```
- Keep `npm start` and the same entry file path; the composition root may export `app` for tests and call `listen` only when run directly (`require.main === module`).
- Keep plain-text responses (`res.send('Bad Request')`) where the original used text, and JSON where it used JSON.

## Deprecated / legacy in this stack
| Usage | Replacement | Note |
|---|---|---|
| `require('body-parser')` | `express.json()` / `express.urlencoded()` | built into Express ≥ 4.16 |
| `new Buffer(x)` | `Buffer.from(x)` | DEP0005 |
| `url.parse()` | `new URL()` | DEP0169 |
| `fs.exists()` | `fs.existsSync()` / `fs.promises.access()` | DEP0034 |
| `crypto.createCipher()` | `crypto.createCipheriv()` | removed in Node 22 |
| `res.send(status, body)`, `res.json(status, obj)`, `req.param(name)`, `res.sendfile()` | `res.status(s).send(b)`, `req.params/query/body`, `res.sendFile()` | removed in Express 5 |
| lockfile packages with `"deprecated"` (`inflight`, `glob@7`, `rimraf@3`, `npmlog`, `tar@6`...) | upgrade the direct dependency that pulls them | version bump → usually deferred |

The callback API of `sqlite3` is **not** deprecated; wrapping it in promises is a readability improvement (T-09), not an AP-14 finding.

## Pitfalls
- `this.lastID` / `this.changes` exist only in a `function` callback of `db.run`, never in an arrow function.
- Errors thrown inside a sqlite3 callback are not caught by Express → the process crashes. Wrap callbacks in promises and use `asyncHandler` so errors reach the error middleware.
- `db.serialize()` only orders statements; it is not a transaction. Use `BEGIN`/`COMMIT`/`ROLLBACK` (T-09).
- Express 4 does not catch rejected promises from async handlers: wrap them (`asyncHandler`) or the request hangs.
- Response ordering that depended on callback completion order is not a contract; sort deterministically and say so.
- Mutating exported primitives (`module.exports = { total }` then `total += x`) never updates importers — remove such state or move it to a model.
- Use `crypto.scryptSync`/`randomBytes` (built-in) for password hashing: no new dependency.
- Signed auth tokens (T-13) with `crypto.createHmac('sha256', key)` + `crypto.timingSafeEqual` (built-in); `jsonwebtoken` only if it is already a dependency. Guards are route-level middleware: `router.get(path, requireAuth('admin'), handler)`.
