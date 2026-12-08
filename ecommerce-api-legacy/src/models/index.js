module.exports = (db) => ({
    users: require('./userModel')(db),
    courses: require('./courseModel')(db),
    enrollments: require('./enrollmentModel')(db),
    payments: require('./paymentModel')(db),
    auditLogs: require('./auditLogModel')(db),
});
