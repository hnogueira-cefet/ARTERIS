const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');
const controller = require('../controllers/dashboardController');

const router = express.Router();

router.get('/status', asyncHandler(controller.status));

module.exports = router;
