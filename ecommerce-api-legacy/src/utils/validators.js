const { badRequest } = require('./errors');

const isFilledText = (value) => (typeof value === 'string' || typeof value === 'number') && String(value).trim() !== '';

function toPositiveInt(value) {
    const number = Number(value);
    return Number.isInteger(number) && number > 0 ? number : null;
}

// Public field names (usr, eml, pwd, c_id, card) are part of the contract.
function validateCheckout(body) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body || {};
    if (![usr, eml, pwd, rawCourseId, card].every(isFilledText)) throw badRequest();
    const courseId = toPositiveInt(rawCourseId);
    if (courseId === null) throw badRequest();
    return { name: String(usr), email: String(eml), password: String(pwd), courseId, cardNumber: String(card) };
}

function validateLogin(body) {
    const { eml, pwd } = body || {};
    if (!isFilledText(eml) || !isFilledText(pwd)) throw badRequest();
    return { email: String(eml), password: String(pwd) };
}

function validateId(value) {
    const id = toPositiveInt(value);
    if (id === null) throw badRequest();
    return id;
}

module.exports = { validateCheckout, validateLogin, validateId };
