const { validateCheckout } = require('../utils/validators');

module.exports = ({ checkoutService }) => ({
    create: async (req, res) => {
        const { enrollmentId } = await checkoutService.checkout(validateCheckout(req.body));
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    },
});
