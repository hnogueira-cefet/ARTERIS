const logger = require('../utils/logger');
const evolutionService = require('../services/evolutionService');
const arterisService = require('../services/arterisService');
const conversationService = require('../services/conversationService');

const FALLBACK_REPLY =
  'Desculpe, tive um problema ao consultar os dados da rodovia. Tente novamente em instantes ou reformule sua pergunta (ex.: "Quais os trechos mais críticos?" ou "Por que o km 295-300 foi priorizado?").';

async function handleEvolutionWebhook(req, res) {
  res.status(200).json({ received: true });

  try {
    const parsed = evolutionService.parseWebhook(req.body);
    if (!parsed) {
      logger.debug('Webhook ignorado (não é mensagem de texto de cliente).');
      return;
    }

    if (conversationService.isDuplicateWebhook(parsed.messageId)) {
      logger.debug(`Webhook duplicado ignorado: ${parsed.messageId}`);
      return;
    }
    conversationService.markWebhookProcessed(parsed.messageId);

    const contactLabel =
      parsed.rawId !== parsed.phone ? `${parsed.phone} (LID ${parsed.rawId})` : parsed.phone;
    logger.info(`Mensagem recebida de ${contactLabel}: "${parsed.text}"`);

    const contact = conversationService.upsertContact({
      phone: parsed.phone,
      rawId: parsed.rawId,
      name: parsed.name,
    });

    conversationService.addMessage({
      contactId: contact.id,
      role: 'user',
      content: parsed.text,
    });

    const history = conversationService.getRecentForLLM(contact.id);

    let result;
    try {
      result = await arterisService.generateReply({
        history: history.slice(0, -1),
        userMessage: parsed.text,
      });
    } catch (err) {
      logger.error('Falha ao gerar resposta do agente Arteris:', err.message);
      result = { text: FALLBACK_REPLY, provider: 'fallback', chunks: [FALLBACK_REPLY] };
    }

    conversationService.addMessage({
      contactId: contact.id,
      role: 'assistant',
      content: result.text,
    });

    try {
      const totalChars = result.text?.length || 0;
      logger.info(
        `Resposta gerada: ${totalChars} chars → ${result.chunks.length} parte(s) (via ${result.provider}).`,
      );
      await evolutionService.sendTextChunks(parsed, result.chunks);
      logger.info(`Resposta enviada para ${contactLabel} (${result.chunks.length} parte(s)).`);
    } catch (err) {
      logger.error('Falha ao enviar resposta pelo WhatsApp:', err.message);
    }
  } catch (err) {
    logger.error('Erro inesperado no webhook:', err);
  }
}

module.exports = { handleEvolutionWebhook };
