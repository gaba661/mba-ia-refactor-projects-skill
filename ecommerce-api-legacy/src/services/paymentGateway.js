const { PaymentStatus, APPROVED_CARD_PREFIX } = require('../utils/constants');

const maskCard = (cardNumber) => `****${cardNumber.slice(-4)}`;

// Simulated gateway: no real charge is made.
const authorize = (cardNumber) => (cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PaymentStatus.PAID : PaymentStatus.DENIED);

module.exports = { authorize, maskCard };
