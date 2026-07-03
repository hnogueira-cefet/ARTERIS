const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');
const controller = require('../controllers/settingsController');

const router = express.Router();

router.get('/', asyncHandler(controller.get));
router.put('/', asyncHandler(controller.update));

module.exports = router;
