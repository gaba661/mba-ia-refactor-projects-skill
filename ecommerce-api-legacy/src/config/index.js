const crypto = require('crypto');
const logger = require('../utils/logger');

if (!process.env.SECRET_KEY) {
    logger.warn('SECRET_KEY não definido; usando uma chave aleatória nesta execução (tokens não sobrevivem a reinícios).');
}

const config = Object.freeze({
    port: Number(process.env.PORT) || 3000,
    dbPath: process.env.DB_PATH || ':memory:',
    secretKey: process.env.SECRET_KEY || crypto.randomBytes(32).toString('hex'),
    tokenTtlSeconds: Number(process.env.TOKEN_TTL_SECONDS) || 3600,
    adminEmails: (process.env.ADMIN_EMAILS || '')
        .split(',')
        .map((email) => email.trim().toLowerCase())
        .filter(Boolean),
});

module.exports = config;
