import { useEffect, useState } from 'react';
import api from '../api/client.js';
import Toast from '../components/Toast.jsx';

const initialState = {
  evolution_url: '',
  evolution_api_key: '',
  evolution_instance: '',
  arteris_api_url: '',
};

export default function Settings() {
  const [form, setForm] = useState(initialState);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState(null);

  async function load() {
    try {
      const { data } = await api.get('/settings');
      setForm({ ...initialState, ...data.settings });
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function save(e) {
    e.preventDefault();
    setSaving(true);
    try {
      const { data } = await api.put('/settings', form);
      setForm({ ...initialState, ...data.settings });
      setToast({ type: 'ok', message: 'Configurações salvas com sucesso.' });
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div>
        <div className="page-header">
          <h1 className="page-title">Configurações</h1>
        </div>
        <div className="card">Carregando…</div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Configurações</h1>
          <p className="page-subtitle">
            Credenciais da Evolution API (WhatsApp) e URL do backend Arteris.
          </p>
        </div>
      </div>

      <form onSubmit={save}>
        <div className="grid grid-2" style={{ marginBottom: 16 }}>
          <div className="card">
            <h3 className="card-title">Evolution API (WhatsApp)</h3>

            <div className="field">
              <label>URL Evolution API</label>
              <input
                type="text"
                placeholder="http://localhost:8080"
                value={form.evolution_url || ''}
                onChange={(e) => update('evolution_url', e.target.value)}
              />
            </div>

            <div className="field">
              <label>API Key Evolution</label>
              <input
                type="password"
                placeholder="••••••••"
                value={form.evolution_api_key || ''}
                onChange={(e) => update('evolution_api_key', e.target.value)}
              />
            </div>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>Nome da instância</label>
              <input
                type="text"
                placeholder="arteris"
                value={form.evolution_instance || ''}
                onChange={(e) => update('evolution_instance', e.target.value)}
              />
              <span className="hint">
                Webhook na Evolution:{' '}
                <code>http://SEU_HOST:3001/api/webhook/evolution</code>
              </span>
            </div>
          </div>

          <div className="card">
            <h3 className="card-title">Backend Arteris (Agente IA)</h3>

            <div className="field" style={{ marginBottom: 0 }}>
              <label>URL da API FastAPI</label>
              <input
                type="text"
                placeholder="http://127.0.0.1:8001"
                value={form.arteris_api_url || ''}
                onChange={(e) => update('arteris_api_url', e.target.value)}
              />
              <span className="hint">
                O agente usa <code>POST /api/chat</code> com contexto ML, ESG e dados da BR-101/RJ.
                Configure <code>GROQ_API_KEY</code> no <code>.env</code> do projeto Arteris.
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 12 }}>
          <button className="btn" type="submit" disabled={saving}>
            {saving ? <span className="loader" /> : 'Salvar configurações'}
          </button>
          <button className="btn btn-secondary" type="button" onClick={load} disabled={saving}>
            Descartar alterações
          </button>
        </div>
      </form>

      <Toast message={toast?.message} type={toast?.type} onDismiss={() => setToast(null)} />
    </div>
  );
}
