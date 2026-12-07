const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = ({ userController }) => {
    const router = express.Router();
    router.delete('/users/:id', asyncHandler(userController.remove));
    return router;
};
