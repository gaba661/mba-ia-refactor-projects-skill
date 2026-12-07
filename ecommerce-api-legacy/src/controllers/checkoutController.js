const { validateCheckout } = require('../utils/validators');
const { Messages } = require('../utils/constants');

module.exports = ({ checkoutService }) => ({
    checkout: async (req, res) => {
        const input = validateCheckout(req.body);
        const { enrollmentId } = await checkoutService.checkout(input);
        res.status(200).json({ msg: Messages.CHECKOUT_SUCCESS, enrollment_id: enrollmentId });
    },
});
