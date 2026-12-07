const { HttpError } = require('./errors');
const { Messages } = require('./constants');

const isNonEmptyString = (v) => typeof v === 'string' && v.length > 0;

// Campos públicos do contrato: usr, eml, pwd, c_id, card (mantidos).
function validateCheckout(body) {
    const { usr, eml, pwd, c_id: courseId, card } = body || {};

    if (!usr || !eml || !courseId || !card) throw new HttpError(400, Messages.BAD_REQUEST);
    if (!isNonEmptyString(usr) || !isNonEmptyString(eml) || !isNonEmptyString(card)) {
        throw new HttpError(400, Messages.BAD_REQUEST);
    }
    if (typeof courseId !== 'number' && typeof courseId !== 'string') throw new HttpError(400, Messages.BAD_REQUEST);
    if (pwd !== undefined && pwd !== null && typeof pwd !== 'string') throw new HttpError(400, Messages.BAD_REQUEST);

    return { name: usr, email: eml, password: pwd || null, courseId, cardNumber: card };
}

function maskCard(cardNumber) {
    return `****${String(cardNumber).slice(-4)}`;
}

module.exports = { validateCheckout, maskCard };
