const { HttpError } = require('../utils/errors');
const { verifyPassword } = require('../utils/password');
const { Roles } = require('../utils/constants');

// The users table has no role column: admins are listed in ADMIN_EMAILS (unset → nobody is admin).
module.exports = ({ models, tokens, adminEmails }) => {
    const roleOf = (user) => (adminEmails.includes(String(user.email).toLowerCase()) ? Roles.ADMIN : Roles.USER);

    return {
        async login({ email, password }) {
            const user = await models.users.findByEmailWithPassword(email);
            if (!user || !verifyPassword(password, user.pass)) throw new HttpError(401, 'Credenciais inválidas');
            return { token: tokens.issue(user) };
        },
        // Reloads the user so tokens of deleted accounts stop working; the email check
        // keeps a token from matching a different account that later reuses the same id.
        async authenticate(token) {
            const claims = tokens.verify(token);
            if (!claims) return null;
            const user = await models.users.findById(claims.sub);
            if (!user || user.email !== claims.email) return null;
            return { id: user.id, role: roleOf(user) };
        },
    };
};
