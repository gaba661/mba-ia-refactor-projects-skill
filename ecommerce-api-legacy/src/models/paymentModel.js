const { run } = require('../database/connection');

module.exports = (db) => ({
    create: (enrollmentId, amount, status) => run(db,
        'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]),
});
