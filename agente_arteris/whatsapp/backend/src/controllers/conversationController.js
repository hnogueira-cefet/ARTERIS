const conversationService = require('../services/conversationService');
const evolutionService = require('../services/evolutionService');

async function list(req, res) {
  const items = conversationService.listConversations();
  res.json({ items });
}

async function getOne(req, res) {
  const contactId = parseInt(req.params.contactId, 10);
  const contact = conversationService.getContactById(contactId);
  if (!contact) {
    return res.status(404).json({ error: 'Contato não encontrado.' });
  }
  const messages = conversationService.getHistory(contactId);
  res.json({ contact, messages });
}

async function reply(req, res) {
  const contactId = parseInt(req.params.contactId, 10);
  const { content } = req.body || {};
  if (!content || typeof content !== 'string') {
    return res.status(400).json({ error: 'Conteúdo da mensagem é obrigatório.' });
  }
  const contact = conversationService.getContactById(contactId);
  if (!contact) {
    return res.status(404).json({ error: 'Contato não encontrado.' });
  }

  await evolutionService.sendText(contact.phone, content);

  const message = conversationService.addMessage({
    contactId,
    role: 'manual',
    content,
  });

  res.json({ ok: true, message });
}

module.exports = { list, getOne, reply };
