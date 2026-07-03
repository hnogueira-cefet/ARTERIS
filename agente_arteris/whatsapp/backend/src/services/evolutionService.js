const axios = require('axios');
const logger = require('../utils/logger');
const { getEffectiveConfig } = require('./settingsService');
const { resolveCanonicalPhone } = require('./contactResolver');

function client() {
  const cfg = getEffectiveConfig();
  if (!cfg.evolution.url || !cfg.evolution.apiKey) {
    throw new Error('Evolution API não configurada.');
  }
  return axios.create({
    baseURL: cfg.evolution.url.replace(/\/$/, ''),
    timeout: 15000,
    headers: {
      apikey: cfg.evolution.apiKey,
      'Content-Type': 'application/json',
    },
  });
}

async function sendText(phone, text) {
  const cfg = getEffectiveConfig();
  const http = client();

  try {
    const { data } = await http.post(
      `/message/sendText/${encodeURIComponent(cfg.evolution.instance)}`,
      { number: phone, text },
    );
    return data;
  } catch (err) {
    logger.error('Falha ao enviar texto pela Evolution:', err.response?.data || err.message);
    throw new Error('Falha ao enviar mensagem pelo WhatsApp.');
  }
}

async function checkStatus() {
  const cfg = getEffectiveConfig();
  if (!cfg.evolution.url || !cfg.evolution.apiKey || !cfg.evolution.instance) {
    return { ok: false, reason: 'Evolution API não configurada.' };
  }
  try {
    const http = client();
    const { data } = await http.get(
      `/instance/connectionState/${encodeURIComponent(cfg.evolution.instance)}`,
    );
    const state =
      data?.instance?.state || data?.state || data?.instance?.connectionStatus || 'unknown';
    return { ok: state === 'open' || state === 'connected', state, raw: data };
  } catch (err) {
    return { ok: false, reason: err.response?.data?.message || err.message };
  }
}

function isAcceptedMessageEvent(event) {
  if (!event) return true;
  const normalized = String(event).toLowerCase().replace(/_/g, '.');
  return normalized === 'messages.upsert';
}

function parseWebhook(body) {
  if (!body || typeof body !== 'object') return null;

  const event = body.event || body.type;
  if (event && !isAcceptedMessageEvent(event)) {
    return null;
  }

  const data = body.data || body;

  const fromMe = data?.key?.fromMe ?? data?.fromMe ?? false;
  if (fromMe) return null;

  const remoteJid = data?.key?.remoteJid || data?.remoteJid || data?.from;
  if (!remoteJid) return null;

  if (String(remoteJid).endsWith('@g.us')) return null;

  const rawId = String(remoteJid).split('@')[0];
  if (!rawId) return null;

  const phone = resolveCanonicalPhone({ remoteJid, data });
  if (!phone) return null;

  const message =
    data?.message?.conversation ||
    data?.message?.extendedTextMessage?.text ||
    data?.message?.buttonsResponseMessage?.selectedDisplayText ||
    data?.message?.listResponseMessage?.title ||
    data?.message?.imageMessage?.caption ||
    data?.message?.videoMessage?.caption ||
    data?.text ||
    data?.body ||
    null;

  if (!message || typeof message !== 'string') return null;

  const pushName = data?.pushName || data?.notifyName || data?.profileName || null;
  const messageId = data?.key?.id || data?.messageId || null;

  return {
    phone,
    rawId,
    name: pushName,
    text: message.trim(),
    messageId,
    remoteJid: String(remoteJid),
  };
}

module.exports = { sendText, checkStatus, parseWebhook };
