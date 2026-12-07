const express = require('express');
const checkoutRoutes = require('./checkoutRoutes');
const adminRoutes = require('./adminRoutes');
const userRoutes = require('./userRoutes');

module.exports = (controllers) => {
    const router = express.Router();
    router.use(checkoutRoutes(controllers));
    router.use(adminRoutes(controllers));
    router.use(userRoutes(controllers));
    return router;
};
