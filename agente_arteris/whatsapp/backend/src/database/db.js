const Database = require('better-sqlite3');
const config = require('../config');
const logger = require('../utils/logger');

let db;

function getDb() {
  if (!db) {
    db = new Database(config.dbPath);
    db.pragma('journal_mode = WAL');
    db.pragma('foreign_keys = ON');
  }
  return db;
}

function initDatabase() {
  const database = getDb();

  database.exec(`
    CREATE TABLE IF NOT EXISTS contacts (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      phone TEXT NOT NULL UNIQUE,
      name TEXT,
      created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS conversations (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      contact_id INTEGER NOT NULL,
      role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system', 'manual')),
      content TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT (datetime('now')),
      FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_conversations_contact ON conversations(contact_id, created_at);

    CREATE TABLE IF NOT EXISTS settings (
      id INTEGER PRIMARY KEY CHECK (id = 1),
      evolution_url TEXT,
      evolution_api_key TEXT,
      evolution_instance TEXT,
      arteris_api_url TEXT,
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS lid_mappings (
      lid TEXT NOT NULL PRIMARY KEY,
      phone TEXT NOT NULL,
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS processed_webhooks (
      message_id TEXT NOT NULL PRIMARY KEY,
      processed_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE INDEX IF NOT EXISTS idx_processed_webhooks_at ON processed_webhooks(processed_at);
  `);

  const existing = database.prepare('SELECT id FROM settings WHERE id = 1').get();
  if (!existing) {
    database
      .prepare(
        `INSERT INTO settings (id, evolution_url, evolution_api_key, evolution_instance, arteris_api_url)
         VALUES (1, ?, ?, ?, ?)`,
      )
      .run(
        config.evolution.url,
        config.evolution.apiKey,
        config.evolution.instance,
        config.arteris.apiUrl,
      );
    logger.info('Configurações iniciais criadas no banco.');
  } else if (config.evolution.url) {
    const row = database.prepare('SELECT evolution_url, arteris_api_url FROM settings WHERE id = 1').get();
    const staleLocal =
      !row?.evolution_url ||
      row.evolution_url.includes('localhost') ||
      row.evolution_url.includes('127.0.0.1');
    if (staleLocal && !config.evolution.url.includes('localhost')) {
      database
        .prepare(
          `UPDATE settings
             SET evolution_url = ?, evolution_api_key = ?, evolution_instance = ?, arteris_api_url = ?,
                 updated_at = datetime('now')
           WHERE id = 1`,
        )
        .run(
          config.evolution.url,
          config.evolution.apiKey,
          config.evolution.instance,
          config.arteris.apiUrl,
        );
      logger.info('Configurações do banco sincronizadas com variáveis de ambiente.');
    }
  }

  database
    .prepare(
      `DELETE FROM processed_webhooks
       WHERE datetime(processed_at) < datetime('now', '-24 hours')`,
    )
    .run();

  logger.info(`Banco SQLite pronto em ${config.dbPath}`);
}

module.exports = { getDb, initDatabase };
