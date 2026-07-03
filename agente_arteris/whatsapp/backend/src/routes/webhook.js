const express = require('express');
const { handleEvolutionWebhook } = require('../controllers/webhookController');

const router = express.Router();

router.post('/evolution', handleEvolutionWebhook);
router.post('/evolution/:event', handleEvolutionWebhook);

module.exports = router;
