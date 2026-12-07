const sqlite3 = require('sqlite3');

function createConnection(dbPath) {
    return new sqlite3.Database(dbPath);
}

const run = (db, sql, params = []) => new Promise((resolve, reject) => {
    // function (não arrow) para ter acesso a this.lastID / this.changes
    db.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        return resolve({ lastID: this.lastID, changes: this.changes });
    });
});

const get = (db, sql, params = []) => new Promise((resolve, reject) => {
    db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
});

const all = (db, sql, params = []) => new Promise((resolve, reject) => {
    db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
});

// Uma única conexão: as transações são serializadas para que BEGINs concorrentes não colidam.
const queues = new WeakMap();

function inTransaction(db, fn) {
    const previous = queues.get(db) || Promise.resolve();
    const current = previous.then(async () => {
        await run(db, 'BEGIN');
        try {
            const result = await fn();
            await run(db, 'COMMIT');
            return result;
        } catch (err) {
            await run(db, 'ROLLBACK');
            throw err;
        }
    });
    queues.set(db, current.catch(() => {}));
    return current;
}

module.exports = { createConnection, run, get, all, inTransaction };
