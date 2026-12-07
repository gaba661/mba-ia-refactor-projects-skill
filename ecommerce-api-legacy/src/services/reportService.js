const { PaymentStatus } = require('../utils/constants');

const UNKNOWN_STUDENT = 'Unknown';

function groupByCourse(rows) {
    const byCourse = new Map();
    for (const row of rows) {
        if (!byCourse.has(row.course_id)) {
            byCourse.set(row.course_id, { course: row.title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const entry = byCourse.get(row.course_id);
        if (row.status === PaymentStatus.PAID) entry.revenue += row.amount;
        entry.students.push({
            student: row.student_name ?? UNKNOWN_STUDENT,
            paid: row.amount ?? 0,
        });
    }
    return [...byCourse.values()];
}

module.exports = ({ models }) => ({
    async financialReport() {
        return groupByCourse(await models.courses.findAllWithEnrollmentPayments());
    },
});
