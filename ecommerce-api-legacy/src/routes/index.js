const express = require('express');
const asyncHandler = require('../utils/asyncHandler');
const { Roles } = require('../utils/constants');

// Access policy:
//   POST   /api/login                   → public
//   POST   /api/checkout                → public (existing customers must send their password)
//   GET    /api/admin/financial-report  → admin
//   DELETE /api/users/:id               → admin
module.exports = ({ controllers, requireAuth }) => {
    const router = express.Router();
    router.post('/login', asyncHandler(controllers.auth.login));
    router.post('/checkout', asyncHandler(controllers.checkout.create));
    router.get('/admin/financial-report', requireAuth(Roles.ADMIN), asyncHandler(controllers.report.financial));
    router.delete('/users/:id', requireAuth(Roles.ADMIN), asyncHandler(controllers.user.remove));
    return router;
};
