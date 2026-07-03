const conversationService = require('../services/conversationService');
const evolutionService = require('../services/evolutionService');
const arterisService = require('../services/arterisService');

async function status(req, res) {
  const [whatsapp, arteris] = await Promise.all([
    evolutionService.checkStatus(),
    arterisService.checkStatus(),
  ]);

  const metrics = conversationService.getMetrics();

  res.json({
    whatsapp,
    arteris,
    metrics,
    serverTime: new Date().toISOString(),
  });
}

module.exports = { status };
