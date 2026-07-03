const path = require('path');

const config = {
  port: parseInt(process.env.PORT || '3001', 10),
  nodeEnv: process.env.NODE_ENV || 'development',

  dbPath: process.env.DB_PATH || path.join(__dirname, '..', '..', '..', 'data', 'whatsapp.sqlite'),

  historyWindow: parseInt(process.env.HISTORY_WINDOW || '10', 10),

  evolution: {
    url: process.env.EVOLUTION_API_URL || '',
    apiKey: process.env.EVOLUTION_API_KEY || '',
    instance: process.env.INSTANCE_NAME || process.env.EVOLUTION_INSTANCE_NAME || '',
  },

  arteris: {
    apiUrl: process.env.ARTERIS_API_URL || 'http://127.0.0.1:8001',
  },
};

module.exports = config;
