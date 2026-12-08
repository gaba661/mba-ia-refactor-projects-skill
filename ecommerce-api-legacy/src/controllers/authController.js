const { validateLogin } = require('../utils/validators');

module.exports = ({ authService }) => ({
    login: async (req, res) => {
        res.status(200).json(await authService.login(validateLogin(req.body)));
    },
});
