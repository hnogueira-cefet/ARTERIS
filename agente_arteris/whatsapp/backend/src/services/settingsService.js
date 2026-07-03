const { getDb } = require('../database/db');
const config = require('../config');

function getSettings() {
  const db = getDb();
  const row = db.prepare('SELECT * FROM settings WHERE id = 1').get();
  if (!row) {
    return {
      evolution_url: config.evolution.url,
      evolution_api_key: config.evolution.apiKey,
      evolution_instance: config.evolution.instance,
      arteris_api_url: config.arteris.apiUrl,
      updated_at: null,
    };
  }
  return row;
}

function updateSettings(patch) {
  const db = getDb();
  const current = getSettings();

  const next = {
    evolution_url: patch.evolution_url ?? current.evolution_url,
    evolution_api_key: patch.evolution_api_key ?? current.evolution_api_key,
    evolution_instance: patch.evolution_instance ?? current.evolution_instance,
    arteris_api_url: patch.arteris_api_url ?? current.arteris_api_url,
  };

  db.prepare(
    `UPDATE settings
       SET evolution_url = @evolution_url,
           evolution_api_key = @evolution_api_key,
           evolution_instance = @evolution_instance,
           arteris_api_url = @arteris_api_url,
           updated_at = datetime('now')
     WHERE id = 1`,
  ).run(next);

  return getSettings();
}

function getEffectiveConfig() {
  const s = getSettings();
  return {
    evolution: {
      url: s.evolution_url || config.evolution.url,
      apiKey: s.evolution_api_key || config.evolution.apiKey,
      instance: s.evolution_instance || config.evolution.instance,
    },
    arteris: {
      apiUrl: s.arteris_api_url || config.arteris.apiUrl,
    },
  };
}

module.exports = { getSettings, updateSettings, getEffectiveConfig };
