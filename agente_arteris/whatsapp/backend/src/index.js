const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '..', '..', '.env') });
require('dotenv').config({ path: path.join(__dirname, '..', '..', '..', '.env') });

const express = require('express');
const cors = require('cors');
const morgan = require('morgan');
const fs = require('fs');

const config = require('./config');
const { initDatabase } = require('./database/db');
const { refreshLidCache } = require('./services/contactResolver');
const routes = require('./routes');
const errorHandler = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

const dataDir = path.dirname(config.dbPath);
if (!fs.existsSync(dataDir)) {
  fs.mkdirSync(dataDir, { recursive: true });
}

initDatabase();
refreshLidCache();

const app = express();

app.use(cors());
app.use(express.json({ limit: '2mb' }));
app.use(morgan('dev'));

app.use('/api', routes);

app.use((req, res) => {
  res.status(404).json({ error: 'Rota não encontrada.' });
});

app.use(errorHandler);

app.listen(config.port, () => {
  logger.info(`Bridge WhatsApp Arteris rodando em http://localhost:${config.port}`);
  logger.info(`API Arteris: ${config.arteris.apiUrl}`);
});
