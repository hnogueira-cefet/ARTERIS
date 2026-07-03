const express = require('express');

const webhook = require('./webhook');
const conversations = require('./conversations');
const dashboard = require('./dashboard');
const settings = require('./settings');
const promptTester = require('./promptTester');

const router = express.Router();

router.get('/health', (_req, res) =>
  res.json({ ok: true, service: 'arteris-whatsapp-bridge', ts: new Date().toISOString() }),
);

router.use('/webhook', webhook);
router.use('/dashboard', dashboard);
router.use('/conversations', conversations);
router.use('/settings', settings);
router.use('/prompt-tester', promptTester);

module.exports = router;
