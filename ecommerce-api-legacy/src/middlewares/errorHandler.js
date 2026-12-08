const logger = require('../utils/logger');

// Plain-text bodies, like the original API. Internal details are never sent to the client.
module.exports = (err, req, res, next) => {
    if (res.headersSent) return next(err);
    if (err.type === 'entity.parse.failed') return res.status(400).send('Bad Request');
    if (err.status && err.status < 500) return res.status(err.status).send(err.message);
    logger.error(err.stack || String(err));
    return res.status(500).send('Erro interno');
};
