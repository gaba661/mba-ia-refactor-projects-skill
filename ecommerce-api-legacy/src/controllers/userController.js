const { validateId } = require('../utils/validators');

module.exports = ({ models, db }) => ({
    remove: async (req, res) => {
        const id = validateId(req.params.id);
        await db.inTransaction(() => models.users.remove(id));
        // Response text kept verbatim: it is part of the public contract.
        res.send('Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.');
    },
});
