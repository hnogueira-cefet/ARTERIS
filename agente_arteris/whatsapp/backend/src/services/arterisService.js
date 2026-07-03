const axios = require('axios');
const logger = require('../utils/logger');
const { formatForWhatsApp, splitWhatsAppMessages } = require('../utils/whatsappFormat');
const { getEffectiveConfig } = require('./settingsService');

function buildPergunta(history, userMessage) {
  if (!history || history.length === 0) return userMessage;

  const lines = history.map((m) => {
    const label = m.role === 'user' ? 'Usuário' : 'Assistente';
    return `${label}: ${m.content}`;
  });

  return [
    'Você está continuando uma conversa no WhatsApp sobre rodovias inteligentes da Arteris.',
    'Use o histórico abaixo para entender a intenção do usuário.',
    'Se o assistente pediu um trecho (km) e o usuário respondeu com o trecho, responda à pergunta ORIGINAL — não peça o trecho novamente.',
    '',
    'Contexto da conversa recente:',
    ...lines,
    '',
    `Pergunta atual: ${userMessage}`,
  ].join('\n');
}

/**
 * Chama o agente IA do backend Arteris (POST /api/chat).
 * @returns {Promise<{ text: string, provider: string, chunks: string[] }>}
 */
async function generateReply({ history, userMessage }) {
  const cfg = getEffectiveConfig();
  const baseUrl = cfg.arteris.apiUrl.replace(/\/$/, '');

  if (!baseUrl) {
    throw new Error('ARTERIS_API_URL não configurada.');
  }

  const pergunta = buildPergunta(history, userMessage);

  try {
    const { data } = await axios.post(
      `${baseUrl}/api/chat`,
      { pergunta },
      {
        headers: { 'Content-Type': 'application/json' },
        timeout: 90000,
      },
    );

    const raw = data?.resposta || '';
    const text = formatForWhatsApp(raw);
    const chunks = splitWhatsAppMessages(text);

    return {
      text,
      provider: data?.provider || 'arteris',
      chunks,
    };
  } catch (err) {
    logger.error('Falha ao chamar API Arteris:', err.response?.data || err.message);
    throw new Error('Não foi possível obter resposta do agente Arteris.');
  }
}

async function checkStatus() {
  const cfg = getEffectiveConfig();
  const baseUrl = cfg.arteris.apiUrl.replace(/\/$/, '');

  if (!baseUrl) {
    return { ok: false, reason: 'URL da API Arteris não configurada.' };
  }

  try {
    const { data } = await axios.get(`${baseUrl}/health`, { timeout: 8000 });
    return {
      ok: data?.status === 'ok',
      platform: data?.platform || 'arteris-ssh',
      url: baseUrl,
    };
  } catch (err) {
    return {
      ok: false,
      reason: err.response?.data?.detail || err.message,
      url: baseUrl,
    };
  }
}

module.exports = { generateReply, checkStatus, buildPergunta };
