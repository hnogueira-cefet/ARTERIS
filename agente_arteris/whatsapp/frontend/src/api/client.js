import axios from 'axios';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:3001';

const api = axios.create({
  baseURL: `${baseURL.replace(/\/$/, '')}/api`,
  timeout: 90000,
});

export default api;
