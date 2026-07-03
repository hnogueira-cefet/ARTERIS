const { getDb } = require('../database/db');
const config = require('../config');
const { saveLidMapping } = require('./contactResolver');

function mergeContactsIntoCanonical(canonicalId, orphanId) {
  if (!canonicalId || !orphanId || canonicalId === orphanId) return;
  const db = getDb();
  db.prepare('UPDATE conversations SET contact_id = ? WHERE contact_id = ?').run(canonicalId, orphanId);
  db.prepare('DELETE FROM contacts WHERE id = ?').run(orphanId);
}

function upsertContact({ phone, name, rawId }) {
  const db = getDb();
  const canonicalPhone = phone;
  const alternateId = rawId && rawId !== canonicalPhone ? rawId : null;

  if (alternateId) {
    saveLidMapping(alternateId, canonicalPhone);
  }

  let contact = db.prepare('SELECT * FROM contacts WHERE phone = ?').get(canonicalPhone);

  if (alternateId) {
    const lidContact = db.prepare('SELECT * FROM contacts WHERE phone = ?').get(alternateId);
    if (lidContact) {
      if (contact && lidContact.id !== contact.id) {
        mergeContactsIntoCanonical(contact.id, lidContact.id);
      } else if (!contact) {
        db.prepare('UPDATE contacts SET phone = ? WHERE id = ?').run(canonicalPhone, lidContact.id);
        contact = db.prepare('SELECT * FROM contacts WHERE id = ?').get(lidContact.id);
      }
    }
  }

  if (contact) {
    if (name && name !== contact.name) {
      db.prepare('UPDATE contacts SET name = ? WHERE id = ?').run(name, contact.id);
      return { ...contact, name };
    }
    return contact;
  }

  const result = db
    .prepare('INSERT INTO contacts (phone, name) VALUES (?, ?)')
    .run(canonicalPhone, name || null);
  return db.prepare('SELECT * FROM contacts WHERE id = ?').get(result.lastInsertRowid);
}

function getContactById(id) {
  return getDb().prepare('SELECT * FROM contacts WHERE id = ?').get(id);
}

function addMessage({ contactId, role, content }) {
  const db = getDb();
  const result = db
    .prepare('INSERT INTO conversations (contact_id, role, content) VALUES (?, ?, ?)')
    .run(contactId, role, content);
  return db.prepare('SELECT * FROM conversations WHERE id = ?').get(result.lastInsertRowid);
}

function getHistory(contactId, limit) {
  const db = getDb();
  return db
    .prepare(
      `SELECT * FROM conversations
       WHERE contact_id = ?
       ORDER BY datetime(created_at) ASC, id ASC
       LIMIT ?`,
    )
    .all(contactId, limit || 1000);
}

function getRecentForLLM(contactId, window) {
  const db = getDb();
  const size = window || config.historyWindow;
  const rows = db
    .prepare(
      `SELECT role, content FROM conversations
       WHERE contact_id = ?
         AND role IN ('user', 'assistant')
       ORDER BY datetime(created_at) DESC, id DESC
       LIMIT ?`,
    )
    .all(contactId, size);
  return rows.reverse();
}

function listConversations() {
  const db = getDb();
  return db
    .prepare(
      `SELECT
         c.id AS contact_id,
         c.phone,
         c.name,
         c.created_at,
         (SELECT content FROM conversations m WHERE m.contact_id = c.id ORDER BY datetime(m.created_at) DESC, m.id DESC LIMIT 1) AS last_message,
         (SELECT role    FROM conversations m WHERE m.contact_id = c.id ORDER BY datetime(m.created_at) DESC, m.id DESC LIMIT 1) AS last_role,
         (SELECT created_at FROM conversations m WHERE m.contact_id = c.id ORDER BY datetime(m.created_at) DESC, m.id DESC LIMIT 1) AS last_at,
         (SELECT COUNT(*) FROM conversations m WHERE m.contact_id = c.id) AS message_count
       FROM contacts c
       ORDER BY datetime(last_at) DESC NULLS LAST, c.id DESC`,
    )
    .all();
}

function getMetrics() {
  const db = getDb();
  const totalMessages = db.prepare('SELECT COUNT(*) AS n FROM conversations').get().n;
  const totalContacts = db.prepare('SELECT COUNT(*) AS n FROM contacts').get().n;
  const activeToday = db
    .prepare(
      `SELECT COUNT(DISTINCT contact_id) AS n
         FROM conversations
        WHERE date(created_at) = date('now')`,
    )
    .get().n;
  const messagesToday = db
    .prepare(`SELECT COUNT(*) AS n FROM conversations WHERE date(created_at) = date('now')`)
    .get().n;
  return { totalMessages, totalContacts, activeToday, messagesToday };
}

function isDuplicateWebhook(messageId) {
  if (!messageId) return false;
  const db = getDb();
  const existing = db.prepare('SELECT message_id FROM processed_webhooks WHERE message_id = ?').get(messageId);
  return Boolean(existing);
}

function markWebhookProcessed(messageId) {
  if (!messageId) return;
  const db = getDb();
  db.prepare('INSERT OR IGNORE INTO processed_webhooks (message_id) VALUES (?)').run(messageId);
}

module.exports = {
  upsertContact,
  getContactById,
  addMessage,
  getHistory,
  getRecentForLLM,
  listConversations,
  getMetrics,
  isDuplicateWebhook,
  markWebhookProcessed,
};
