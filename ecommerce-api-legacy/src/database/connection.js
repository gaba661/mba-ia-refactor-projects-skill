const sqlite3 = require('sqlite3');

function createConnection(dbPath) {
    const raw = new sqlite3.Database(dbPath);
    let queue = Promise.resolve();

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    // Transactions are serialized: the app shares a single sqlite3 connection,
    // so two BEGINs must never overlap.
    function inTransaction(work) {
        const result = queue.then(async () => {
            await run('BEGIN');
            try {
                const value = await work();
                await run('COMMIT');
                return value;
            } catch (err) {
                await run('ROLLBACK');
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    }

    const close = () => new Promise((resolve, reject) => raw.close((err) => (err ? reject(err) : resolve())));

    return { run, get, all, inTransaction, close };
}

module.exports = { createConnection };
