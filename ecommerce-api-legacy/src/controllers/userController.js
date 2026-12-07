const { Messages } = require('../utils/constants');

module.exports = ({ models }) => ({
    remove: async (req, res) => {
        await models.users.deleteById(req.params.id);
        res.send(Messages.USER_DELETED);
    },
});
