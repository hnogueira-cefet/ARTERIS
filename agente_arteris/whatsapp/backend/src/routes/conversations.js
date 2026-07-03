const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');
const controller = require('../controllers/conversationController');

const router = express.Router();

router.get('/', asyncHandler(controller.list));
router.get('/:contactId', asyncHandler(controller.getOne));
router.post('/:contactId/reply', asyncHandler(controller.reply));

module.exports = router;
