const PaymentStatus = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Regra do gateway simulado: apenas cartões com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

const Messages = Object.freeze({
    BAD_REQUEST: 'Bad Request',
    COURSE_NOT_FOUND: 'Curso não encontrado',
    PAYMENT_DENIED: 'Pagamento recusado',
    CHECKOUT_SUCCESS: 'Sucesso',
    USER_DELETED: 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.',
    INTERNAL_ERROR: 'Erro interno',
});

module.exports = { PaymentStatus, APPROVED_CARD_PREFIX, Messages };
