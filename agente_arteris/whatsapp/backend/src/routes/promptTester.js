const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');
const controller = require('../controllers/promptTesterController');

const router = express.Router();

router.post('/', asyncHandler(controller.test));

module.exports = router;
