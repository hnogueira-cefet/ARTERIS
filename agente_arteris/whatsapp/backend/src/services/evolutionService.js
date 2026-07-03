const axios = require('axios');
const logger = require('../utils/logger');
const { getEffectiveConfig } = require('./settingsService');
const { resolveCanonicalPhone, saveLidMapping } = require('./contactResolver');

function client() {
  const cfg = getEffectiveConfig();
  if (!cfg.evolution.url || !cfg.evolution.apiKey) {
    throw new Error('Evolution API não configurada.');
  }
  return axios.create({
    baseURL: cfg.evolution.url.replace(/\/$/, ''),
    timeout: 20000,
    headers: {
      apikey: cfg.evolution.apiKey,
      'Content-Type': 'application/json',
    },
  });
}

function pickJid(jids, suffix) {
  return jids.find((j) => String(j).endsWith(suffix)) || null;
}

function collectJids(ctx) {
  return [ctx?.remoteJid, ctx?.remoteJidAlt].filter(Boolean).map(String);
}

function resolveLidJid(ctx) {
  return pickJid(collectJids(ctx), '@lid');
}

function resolvePnJid(ctx) {
  const jids = collectJids(ctx);
  const pn = pickJid(jids, '@s.whatsapp.net');
  if (pn) return pn;
  if (ctx?.phone) return `${ctx.phone}@s.whatsapp.net`;
  return null;
}

/**
 * Contatos iOS/LID precisam de rota @lid; envio via @s.whatsapp.net aparece no Manager
 * mas falha no celular (Evolution resolve LID→PN no cache OnWhatsapp).
 */
function needsLidDelivery(ctx) {
  if (!ctx || typeof ctx !== 'object') return false;
  return (
    String(ctx.source || '').toLowerCase() === 'ios' ||
    String(ctx.addressingMode || '').toLowerCase() === 'lid' ||
    String(ctx.remoteJid || '').endsWith('@lid') ||
    String(ctx.remoteJidAlt || '').endsWith('@lid')
  );
}

/**
 * Monta candidatos de envio. Para iOS/LID, prioriza @lid e evita fallback silencioso para PN
 * (Evolution retorna 201 mas WhatsApp não entrega no aparelho).
 */
function resolveSendTargets(ctx) {
  const lidJid = resolveLidJid(ctx);
  const pnJid = resolvePnJid(ctx);

  if (lidJid && pnJid) {
    saveLidMapping(lidJid.split('@')[0], pnJid.split('@')[0]);
  }

  const targets = [];
  const seen = new Set();
  const add = (jid, label) => {
    if (!jid || seen.has(jid)) return;
    seen.add(jid);
    targets.push({ number: jid, jid, label });
  };

  if (needsLidDelivery(ctx)) {
    add(lidJid, 'lid');
    if (!lidJid) add(pnJid, 'pn');
    return targets;
  }

  add(pnJid, 'pn');
  add(lidJid, 'lid');
  if (ctx?.phone && !pnJid) add(`${ctx.phone}@s.whatsapp.net`, 'phone');
  return targets;
}

function buildQuotedReply(ctx) {
  if (!ctx?.messageId || !ctx?.text) return null;

  const lidJid = resolveLidJid(ctx);
  const pnJid = resolvePnJid(ctx);
  const threadJid = needsLidDelivery(ctx) ? lidJid || pnJid : pnJid || lidJid;
  if (!threadJid) return null;

  return {
    key: {
      id: ctx.messageId,
      remoteJid: threadJid,
      fromMe: false,
    },
    message: {
      conversation: ctx.text,
    },
  };
}

function normalizeDirectRecipient(to) {
  const raw = String(to || '').trim();
  if (!raw) return null;
  if (raw.includes('@')) return raw;
  return `${raw.replace(/\D/g, '')}@s.whatsapp.net`;
}

function buildSendPayload(number, text, options = {}) {
  const payload = {
    number,
    text,
    linkPreview: false,
    delay: options.delay ?? 1200,
  };
  if (options.quoted) payload.quoted = options.quoted;
  return payload;
}

async function postSendText(http, instance, number, text, options = {}) {
  const payload = buildSendPayload(number, text, options);
  const { data } = await http.post(
    `/message/sendText/${encodeURIComponent(instance)}`,
    payload,
  );
  return data;
}

function isSendRecipientError(err) {
  const status = err.response?.status;
  const body = err.response?.data;
  const msg = JSON.stringify(body || err.message || '').toLowerCase();
  return (
    status === 400 ||
    status === 404 ||
    msg.includes('exists') ||
    msg.includes('not found') ||
    msg.includes('bad request')
  );
}

function buildSendStrategies(ctx, targets, options = {}) {
  const useQuoted = !options.skipQuoted;
  const quoted = useQuoted ? buildQuotedReply(ctx) : null;
  const strategies = [];

  for (const target of targets) {
    // Contatos @lid: envio direto sem quoted (quoted+PN aparece no Manager mas não no celular).
    strategies.push({ ...target, label: target.label, quoted: null });
    if (quoted && !needsLidDelivery(ctx)) {
      strategies.push({ ...target, label: `${target.label}+quoted`, quoted });
    }
  }

  const seen = new Set();
  return strategies.filter((s) => {
    const key = `${s.number}|${s.label}|${s.quoted?.key?.remoteJid || ''}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function sendText(to, text, options = {}) {
  const cfg = getEffectiveConfig();
  const http = client();

  const isContext = typeof to === 'object' && to !== null;
  const targets = isContext
    ? resolveSendTargets(to)
    : (() => {
        const number = normalizeDirectRecipient(to);
        return number ? [{ number, jid: number, label: 'direct' }] : [];
      })();

  if (!targets.length || !targets[0].number) {
    throw new Error('Destinatário inválido para envio WhatsApp.');
  }

  const strategies = isContext
    ? buildSendStrategies(to, targets, options)
    : targets.map((t) => ({ ...t, quoted: null }));

  const textLen = String(text || '').length;
  let lastErr;
  for (const strategy of strategies) {
    try {
      const opts = strategy.quoted ? { quoted: strategy.quoted } : {};
      logger.info(
        `Evolution sendText → ${strategy.number} (${strategy.label}, ${textLen} chars)` +
          (strategy.quoted ? ` [quoted ${strategy.quoted.key.remoteJid}]` : ''),
      );
      return await postSendText(http, cfg.evolution.instance, strategy.number, text, opts);
    } catch (err) {
      lastErr = err;
      const detail = err.response?.data || err.message;
      logger.warn(`Envio ${strategy.label} falhou: ${JSON.stringify(detail)}`);
      if (!isSendRecipientError(err)) break;
    }
  }

  logger.error('Falha ao enviar texto pela Evolution:', lastErr?.response?.data || lastErr?.message);
  throw new Error('Falha ao enviar mensagem pelo WhatsApp.');
}

/**
 * Envia resposta em partes com pausa entre blocos (Evolution/@lid).
 */
async function sendTextChunks(ctx, chunks) {
  const delayMs = parseInt(process.env.WHATSAPP_CHUNK_DELAY_MS || '1500', 10);
  const parts = (chunks || []).filter(Boolean);
  if (!parts.length) return;

  for (let i = 0; i < parts.length; i++) {
    const chunk = parts[i];
    const skipQuoted = needsLidDelivery(ctx) || i > 0;
    logger.info(
      `Enviando parte ${i + 1}/${parts.length} (${chunk.length} chars)` +
        (skipQuoted ? ' [sem quoted]' : ''),
    );
    await sendText(ctx, chunk, { skipQuoted });
    if (i < parts.length - 1) {
      await sleep(delayMs);
    }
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
  const remoteJidAlt = data?.key?.remoteJidAlt || data?.remoteJidAlt || null;
  const addressingMode = data?.key?.addressingMode || data?.addressingMode || null;
  const source = data?.source || null;

  if (remoteJidAlt) {
    const lid = [remoteJid, remoteJidAlt].find((j) => String(j).endsWith('@lid'));
    const pn = [remoteJid, remoteJidAlt].find((j) => String(j).endsWith('@s.whatsapp.net'));
    if (lid && pn) {
      saveLidMapping(String(lid).split('@')[0], String(pn).split('@')[0]);
    }
  }

  return {
    phone,
    rawId,
    name: pushName,
    text: message.trim(),
    messageId,
    remoteJid: String(remoteJid),
    remoteJidAlt: remoteJidAlt ? String(remoteJidAlt) : null,
    addressingMode: addressingMode ? String(addressingMode) : null,
    source: source ? String(source) : null,
  };
}

module.exports = {
  sendText,
  sendTextChunks,
  checkStatus,
  parseWebhook,
  resolveSendTargets,
  normalizeDirectRecipient,
  needsLidDelivery,
  buildQuotedReply,
  buildSendStrategies,
};
