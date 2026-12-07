const { run, get } = require('../database/connection');

module.exports = (db) => ({
    findIdByEmail: (email) => get(db, 'SELECT id FROM users WHERE email = ?', [email]),
    create: async ({ name, email, passwordHash }) => {
        const { lastID } = await run(db, 'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    },
    deleteById: (id) => run(db, 'DELETE FROM users WHERE id = ?', [id]),
});
