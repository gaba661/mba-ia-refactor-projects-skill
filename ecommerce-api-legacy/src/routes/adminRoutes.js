const express = require('express');
const asyncHandler = require('../utils/asyncHandler');

module.exports = ({ reportController }) => {
    const router = express.Router();
    router.get('/admin/financial-report', asyncHandler(reportController.financialReport));
    return router;
};
