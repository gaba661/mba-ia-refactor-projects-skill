const { run, inTransaction } = require('./connection');
const { hashPassword } = require('../utils/password');
const { PaymentStatus } = require('../utils/constants');

const TABLES = [
    'CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
    'CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    'CREATE TABLE enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
    'CREATE TABLE payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
    'CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

async function initSchema(db) {
    await inTransaction(db, async () => {
        for (const sql of TABLES) await run(db, sql);

        await run(db, 'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123')]);
        await run(db, 'INSERT INTO courses (title, price, active) VALUES (?, ?, 1), (?, ?, 1)',
            ['Clean Architecture', 997.0, 'Docker', 497.0]);
        await run(db, 'INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)');
        await run(db, 'INSERT INTO payments (enrollment_id, amount, status) VALUES (1, ?, ?)',
            [997.0, PaymentStatus.PAID]);
    });
}

module.exports = { initSchema };
