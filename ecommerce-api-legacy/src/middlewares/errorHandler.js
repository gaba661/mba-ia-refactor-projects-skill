const { HttpError } = require('../utils/errors');
const { Messages } = require('../utils/constants');
const logger = require('../utils/logger');

// eslint-disable-next-line no-unused-vars
module.exports = (err, req, res, next) => {
    if (err instanceof HttpError) return res.status(err.status).send(err.message);

    // Erros do express.json() (JSON malformado, payload grande): 4xx sem stack trace.
    if (err.status >= 400 && err.status < 500) return res.status(err.status).send(Messages.BAD_REQUEST);

    logger.error(`Erro não tratado em ${req.method} ${req.originalUrl}`, err);
    return res.status(500).send(Messages.INTERNAL_ERROR);
};
