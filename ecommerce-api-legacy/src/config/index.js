const logger = require('../utils/logger');

const config = Object.freeze({
    port: Number(process.env.PORT) || 3000,
    dbPath: process.env.DB_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
});

if (!config.paymentGatewayKey) {
    logger.warn('PAYMENT_GATEWAY_KEY não definida; o gateway de pagamento roda sem chave nesta execução');
}

module.exports = config;
