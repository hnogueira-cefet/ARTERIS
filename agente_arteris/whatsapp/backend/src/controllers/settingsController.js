const settingsService = require('../services/settingsService');

function get(_req, res) {
  const settings = settingsService.getSettings();
  res.json({ settings });
}

function update(req, res) {
  const body = req.body || {};
  const allowed = [
    'evolution_url',
    'evolution_api_key',
    'evolution_instance',
    'arteris_api_url',
  ];

  const patch = {};
  for (const key of allowed) {
    if (key in body) patch[key] = body[key];
  }

  const settings = settingsService.updateSettings(patch);
  res.json({ settings });
}

module.exports = { get, update };
