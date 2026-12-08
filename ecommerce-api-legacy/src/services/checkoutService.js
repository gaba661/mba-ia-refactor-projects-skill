const { HttpError } = require('../utils/errors');
const { PaymentStatus } = require('../utils/constants');
const { hashPassword, verifyPassword } = require('../utils/password');
const paymentGateway = require('./paymentGateway');
const logger = require('../utils/logger');

module.exports = ({ db, models }) => ({
    // Everything runs in one transaction: a denied card or any failure leaves no user,
    // enrollment, payment or audit row behind.
    async checkout({ name, email, password, courseId, cardNumber }) {
        const result = await db.inTransaction(async () => {
            const course = await models.courses.findActiveById(courseId);
            if (!course) throw new HttpError(404, 'Curso não encontrado');

            const existingUser = await models.users.findByEmailWithPassword(email);
            if (existingUser && !verifyPassword(password, existingUser.pass)) {
                throw new HttpError(401, 'Credenciais inválidas');
            }

            const status = paymentGateway.authorize(cardNumber);
            if (status === PaymentStatus.DENIED) throw new HttpError(400, 'Pagamento recusado');

            const userId = existingUser
                ? existingUser.id
                : await models.users.create({ name, email, passwordHash: hashPassword(password) });
            const enrollmentId = await models.enrollments.create({ userId, courseId });
            await models.payments.create({ enrollmentId, amount: course.price, status });
            await models.auditLogs.record(`Checkout curso ${courseId} por ${userId}`);
            return { userId, enrollmentId };
        });

        logger.info(`Checkout aprovado: curso=${courseId} usuario=${result.userId} cartao=${paymentGateway.maskCard(cardNumber)}`);
        return result;
    },
});
