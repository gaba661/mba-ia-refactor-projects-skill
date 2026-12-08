const { PaymentStatus, UNKNOWN_STUDENT } = require('../utils/constants');

function groupByCourse(rows) {
    const courses = new Map();
    for (const row of rows) {
        if (!courses.has(row.course_id)) {
            courses.set(row.course_id, { course: row.title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;
        const entry = courses.get(row.course_id);
        if (row.status === PaymentStatus.PAID) entry.revenue += row.amount;
        entry.students.push({ student: row.student_name ?? UNKNOWN_STUDENT, paid: row.amount ?? 0 });
    }
    return [...courses.values()];
}

module.exports = ({ models }) => ({
    async build() {
        return groupByCourse(await models.courses.findRevenueRows());
    },
});
