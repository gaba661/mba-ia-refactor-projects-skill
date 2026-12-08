module.exports = (db) => ({
    findById: (id) => db.get('SELECT id, name, email FROM users WHERE id = ?', [id]),
    findByEmailWithPassword: (email) => db.get('SELECT id, name, email, pass FROM users WHERE email = ?', [email]),
    async create({ name, email, passwordHash }) {
        const { lastID } = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    },
    remove: (id) => db.run('DELETE FROM users WHERE id = ?', [id]),
});
