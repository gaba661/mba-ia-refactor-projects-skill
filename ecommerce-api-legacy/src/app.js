const express = require('express');
const config = require('./config');
const logger = require('./utils/logger');
const { createConnection } = require('./database/connection');
const { initSchema } = require('./database/schema');
const makeUserModel = require('./models/userModel');
const makeCourseModel = require('./models/courseModel');
const makeEnrollmentModel = require('./models/enrollmentModel');
const makePaymentModel = require('./models/paymentModel');
const makeAuditLogModel = require('./models/auditLogModel');
const makeCheckoutService = require('./services/checkoutService');
const makeReportService = require('./services/reportService');
const makeCheckoutController = require('./controllers/checkoutController');
const makeReportController = require('./controllers/reportController');
const makeUserController = require('./controllers/userController');
const makeRoutes = require('./routes');
const errorHandler = require('./middlewares/errorHandler');

function createApp(db) {
    const models = {
        users: makeUserModel(db),
        courses: makeCourseModel(db),
        enrollments: makeEnrollmentModel(db),
        payments: makePaymentModel(db),
        auditLogs: makeAuditLogModel(db),
    };
    const checkoutService = makeCheckoutService({ db, models });
    const reportService = makeReportService({ models });
    const controllers = {
        checkoutController: makeCheckoutController({ checkoutService }),
        reportController: makeReportController({ reportService }),
        userController: makeUserController({ models }),
    };

    const app = express();
    app.use(express.json());
    app.use('/api', makeRoutes(controllers));
    app.use(errorHandler);
    return app;
}

async function start() {
    const db = createConnection(config.dbPath);
    await initSchema(db);
    const app = createApp(db);
    app.listen(config.port, () => {
        logger.info(`Frankenstein LMS rodando na porta ${config.port}...`);
    });
}

if (require.main === module) {
    start().catch((err) => {
        logger.error('Falha ao iniciar a aplicação', err);
        process.exit(1);
    });
}

module.exports = { createApp, start };
