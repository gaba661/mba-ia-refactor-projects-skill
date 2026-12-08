const { COURSE_ACTIVE } = require('../utils/constants');

module.exports = (db) => ({
    findActiveById: (id) => db.get('SELECT id, title, price FROM courses WHERE id = ? AND active = ?', [id, COURSE_ACTIVE]),
    // One row per (course, enrollment) with the student name and the enrollment's first payment.
    findRevenueRows: () => db.all(`
        SELECT c.id AS course_id, c.title, e.id AS enrollment_id, u.name AS student_name,
               p.amount, p.status
          FROM courses c
          LEFT JOIN enrollments e ON e.course_id = c.id
          LEFT JOIN users u ON u.id = e.user_id
          LEFT JOIN payments p ON p.id = (SELECT MIN(id) FROM payments WHERE enrollment_id = e.id)
         ORDER BY c.id, e.id`),
});
