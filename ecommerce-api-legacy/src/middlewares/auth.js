const { HttpError } = require('../utils/errors');

// requireAuth() → any logged-in user; requireAuth('admin') → only those roles.
module.exports = (authService) => (...roles) => async (req, res, next) => {
    try {
        const [scheme, token] = (req.get('Authorization') || '').split(' ');
        const user = scheme === 'Bearer' ? await authService.authenticate(token) : null;
        if (!user) throw new HttpError(401, 'Não autenticado');
        if (roles.length && !roles.includes(user.role)) throw new HttpError(403, 'Acesso negado');
        req.user = user;
        next();
    } catch (err) {
        next(err);
    }
};
