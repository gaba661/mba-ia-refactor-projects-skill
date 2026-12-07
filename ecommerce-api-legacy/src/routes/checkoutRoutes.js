const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = ({ checkoutController }) => {
    const router = express.Router();
    router.post('/checkout', asyncHandler(checkoutController.checkout));
    return router;
};
