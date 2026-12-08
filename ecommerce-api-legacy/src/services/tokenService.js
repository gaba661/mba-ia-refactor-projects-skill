const crypto = require('crypto');

module.exports = ({ secretKey, tokenTtlSeconds }) => {
    const sign = (data) => crypto.createHmac('sha256', secretKey).update(data).digest('base64url');

    return {
        issue(user) {
            const exp = Date.now() + tokenTtlSeconds * 1000;
            const payload = Buffer.from(JSON.stringify({ sub: user.id, email: user.email, exp })).toString('base64url');
            return `${payload}.${sign(payload)}`;
        },
        verify(token) {
            const [payload, signature] = String(token || '').split('.');
            if (!payload || !signature) return null;
            const expected = Buffer.from(sign(payload));
            const given = Buffer.from(signature);
            if (given.length !== expected.length || !crypto.timingSafeEqual(given, expected)) return null;
            try {
                const claims = JSON.parse(Buffer.from(payload, 'base64url').toString());
                return claims.exp > Date.now() ? claims : null;
            } catch {
                return null;
            }
        },
    };
};
