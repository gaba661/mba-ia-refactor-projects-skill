const express = require('express');
const config = require('./config');
const logger = require('./utils/logger');
const { createConnection } = require('./database/connection');
const { initDatabase } = require('./database/schema');
const makeModels = require('./models');
const makeTokenService = require('./services/tokenService');
const makeAuthService = require('./services/authService');
const makeCheckoutService = require('./services/checkoutService');
const makeFinancialReportService = require('./services/financialReportService');
const makeCheckoutController = require('./controllers/checkoutController');
const makeReportController = require('./controllers/reportController');
const makeUserController = require('./controllers/userController');
const makeAuthController = require('./controllers/authController');
const makeRequireAuth = require('./middlewares/auth');
const makeRoutes = require('./routes');
const errorHandler = require('./middlewares/errorHandler');

// Composition root: config → db → models → services → controllers → routes.
async function createApp() {
    const db = createConnection(config.dbPath);
    await initDatabase(db);

    const models = makeModels(db);
    const tokens = makeTokenService(config);
    const authService = makeAuthService({ models, tokens, adminEmails: config.adminEmails });
    const checkoutService = makeCheckoutService({ db, models });
    const financialReportService = makeFinancialReportService({ models });

    const controllers = {
        auth: makeAuthController({ authService }),
        checkout: makeCheckoutController({ checkoutService }),
        report: makeReportController({ financialReportService }),
        user: makeUserController({ models, db }),
    };

    const app = express();
    app.use(express.json());
    app.use('/api', makeRoutes({ controllers, requireAuth: makeRequireAuth(authService) }));
    app.use(errorHandler);
    return app;
}

if (require.main === module) {
    createApp()
        .then((app) => app.listen(config.port, () => logger.info(`Frankenstein LMS rodando na porta ${config.port}...`)))
        .catch((err) => {
            logger.error(`Falha ao iniciar: ${err.stack || err}`);
            process.exit(1);
        });
}

module.exports = { createApp };
