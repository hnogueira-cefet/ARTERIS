const arterisService = require('../services/arterisService');

async function test(req, res) {
  const { message } = req.body || {};

  if (!message || typeof message !== 'string') {
    return res.status(400).json({ error: 'Mensagem é obrigatória.' });
  }

  const result = await arterisService.generateReply({
    history: [],
    userMessage: message,
  });

  res.json({ reply: result.text, provider: result.provider });
}

module.exports = { test };
