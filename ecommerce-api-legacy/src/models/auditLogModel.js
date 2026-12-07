const { run } = require('../database/connection');

module.exports = (db) => ({
    create: (action) => run(db, "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]),
});
