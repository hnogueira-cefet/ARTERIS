const fs = require('fs');
const path = require('path');
const config = require('../config');
const { getDb } = require('../database/db');
const logger = require('../utils/logger');

let lidCache = null;

function getEvolutionInstancesDir() {
  return (
    process.env.EVOLUTION_INSTANCES_PATH ||
    path.join(path.dirname(config.dbPath), 'evolution_instances')
  );
}

function loadLidMappingsFromDisk() {
  const mappings = new Map();
  const baseDir = getEvolutionInstancesDir();

  if (!fs.existsSync(baseDir)) {
    return mappings;
  }

  const walk = (dir) => {
    let entries;
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
        continue;
      }
      if (!entry.name.startsWith('lid-mapping-') || !entry.name.endsWith('.json')) {
        continue;
      }
      try {
        const raw = fs.readFileSync(full, 'utf8').trim();
        const value = JSON.parse(raw);
        const baseName = entry.name.replace(/^lid-mapping-/, '').replace(/_reverse\.json$/, '.json');
        const keyPart = baseName.replace(/\.json$/, '');

        if (entry.name.includes('_reverse')) {
          mappings.set(keyPart, String(value));
        } else {
          mappings.set(String(value), keyPart);
        }
      } catch (err) {
        logger.debug(`Não foi possível ler mapeamento LID ${full}: ${err.message}`);
      }
    }
  };

  walk(baseDir);
  return mappings;
}

function getLidMappings() {
  if (!lidCache) {
    lidCache = loadLidMappingsFromDisk();
    try {
      const db = getDb();
      const rows = db.prepare('SELECT lid, phone FROM lid_mappings').all();
      for (const row of rows) {
        lidCache.set(row.lid, row.phone);
      }
    } catch {
      // tabela ainda não criada
    }
  }
  return lidCache;
}

function refreshLidCache() {
  lidCache = null;
  return getLidMappings();
}

function saveLidMapping(lid, phone) {
  if (!lid || !phone || lid === phone) return;
  const db = getDb();
  db.prepare('INSERT OR REPLACE INTO lid_mappings (lid, phone, updated_at) VALUES (?, ?, datetime(\'now\'))').run(
    lid,
    phone,
  );
  getLidMappings().set(lid, phone);
}

function isLikelyPhoneNumber(id) {
  return /^[1-9]\d{9,14}$/.test(id) && id.length <= 15;
}

function extractFromWebhook(data) {
  const candidates = [
    data?.key?.senderPn,
    data?.key?.participantPn,
    data?.senderPn,
    data?.participantPn,
    data?.key?.remoteJidAlt,
    data?.remoteJidAlt,
    data?.key?.participant,
    data?.participant,
  ];

  for (const raw of candidates) {
    if (!raw || typeof raw !== 'string') continue;
    const id = raw.split('@')[0];
    if (isLikelyPhoneNumber(id)) {
      return id;
    }
  }
  return null;
}

/**
 * Resolve identificador bruto (número ou LID) para telefone canônico.
 */
function resolveCanonicalPhone({ remoteJid, data }) {
  const jid = String(remoteJid || '');
  const rawId = jid.split('@')[0];
  const domain = jid.split('@')[1] || '';

  if (!rawId) return null;

  if (domain === 's.whatsapp.net' && isLikelyPhoneNumber(rawId)) {
    return rawId;
  }

  const fromPayload = extractFromWebhook(data);
  if (fromPayload) {
    if (rawId !== fromPayload && domain === 'lid') {
      saveLidMapping(rawId, fromPayload);
    }
    return fromPayload;
  }

  const mappings = getLidMappings();
  if (mappings.has(rawId)) {
    return mappings.get(rawId);
  }

  if (isLikelyPhoneNumber(rawId)) {
    return rawId;
  }

  return rawId;
}

module.exports = {
  resolveCanonicalPhone,
  saveLidMapping,
  refreshLidCache,
  isLikelyPhoneNumber,
};
