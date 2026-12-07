const { inTransaction } = require('../database/connection');
const { HttpError } = require('../utils/errors');
const { PaymentStatus, APPROVED_CARD_PREFIX, Messages } = require('../utils/constants');
const { hashPassword, randomPassword } = require('../utils/password');
const { maskCard } = require('../utils/validators');
const logger = require('../utils/logger');

function decidePaymentStatus(cardNumber) {
    return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PaymentStatus.PAID : PaymentStatus.DENIED;
}

module.exports = ({ db, models }) => ({
    async checkout({ name, email, password, courseId, cardNumber }) {
        const course = await models.courses.findActiveById(courseId);
        if (!course) throw new HttpError(404, Messages.COURSE_NOT_FOUND);

        logger.info(`Processando pagamento do cartão ${maskCard(cardNumber)} para o curso ${course.id}`);
        const status = decidePaymentStatus(cardNumber);
        // Pagamento é decidido antes de qualquer escrita: recusa não deixa usuário órfão.
        if (status === PaymentStatus.DENIED) throw new HttpError(400, Messages.PAYMENT_DENIED);

        const result = await inTransaction(db, async () => {
            const existing = await models.users.findIdByEmail(email);
            const userId = existing ? existing.id : await models.users.create({
                name, email, passwordHash: hashPassword(password || randomPassword()),
            });
            const enrollmentId = await models.enrollments.create(userId, courseId);
            await models.payments.create(enrollmentId, course.price, status);
            await models.auditLogs.create(`Checkout curso ${courseId} por ${userId}`);
            return { userId, enrollmentId };
        });

        logger.info(`Checkout concluído: matrícula ${result.enrollmentId} do usuário ${result.userId}`);
        return result;
    },
});
