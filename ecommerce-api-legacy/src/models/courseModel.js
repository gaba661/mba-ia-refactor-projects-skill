const { get, all } = require('../database/connection');

module.exports = (db) => ({
    findActiveById: (id) => get(db, 'SELECT id, title, price FROM courses WHERE id = ? AND active = 1', [id]),
    // Uma linha por (curso, matrícula); cursos sem matrícula vêm com colunas da matrícula nulas.
    findAllWithEnrollmentPayments: () => all(db, `
        SELECT c.id AS course_id, c.title, e.id AS enrollment_id,
               u.name AS student_name, p.amount, p.status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN users u ON u.id = e.user_id
        LEFT JOIN payments p ON p.enrollment_id = e.id
        ORDER BY c.id, e.id`),
});
