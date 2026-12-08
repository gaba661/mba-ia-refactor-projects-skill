const PaymentStatus = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Simulated gateway rule kept from the original: cards starting with "4" are approved.
const APPROVED_CARD_PREFIX = '4';
const COURSE_ACTIVE = 1;
const UNKNOWN_STUDENT = 'Unknown';

const Roles = Object.freeze({ ADMIN: 'admin', USER: 'user' });

module.exports = { PaymentStatus, APPROVED_CARD_PREFIX, COURSE_ACTIVE, UNKNOWN_STUDENT, Roles };
