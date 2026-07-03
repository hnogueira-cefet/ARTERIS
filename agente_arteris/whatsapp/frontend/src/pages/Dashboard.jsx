import { useEffect, useState } from 'react';
import api from '../api/client.js';

function StatusPill({ ok, label, reason }) {
  if (ok === null || ok === undefined) {
    return (
      <span className="pill warn" title={reason || ''}>
        <span className="dot" /> {label}: verificando…
      </span>
    );
  }
  return (
    <span className={`pill ${ok ? 'ok' : 'bad'}`} title={reason || ''}>
      <span className="dot" /> {label}: {ok ? 'Online' : 'Offline'}
    </span>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function load() {
    try {
      const { data } = await api.get('/dashboard/status');
      setData(data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.error || err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">
            Status do WhatsApp, do agente Arteris e métricas de conversas.
          </p>
        </div>
        <button className="btn btn-secondary" onClick={load}>
          Atualizar
        </button>
      </div>

      {error && (
        <div className="card" style={{ borderColor: '#fecaca', background: '#fff1f1' }}>
          <strong>Falha ao carregar status:</strong> {error}
        </div>
      )}

      <div className="grid grid-2" style={{ marginBottom: 16 }}>
        <div className="card">
          <h3 className="card-title">WhatsApp (Evolution API)</h3>
          <StatusPill
            ok={data?.whatsapp?.ok}
            label="WhatsApp"
            reason={data?.whatsapp?.reason || data?.whatsapp?.state}
          />
          {data?.whatsapp?.state && (
            <p className="page-subtitle" style={{ marginTop: 8 }}>
              Estado da instância: <strong>{data.whatsapp.state}</strong>
            </p>
          )}
        </div>

        <div className="card">
          <h3 className="card-title">Agente Arteris (FastAPI)</h3>
          <StatusPill
            ok={data?.arteris?.ok}
            label="API Arteris"
            reason={data?.arteris?.reason}
          />
          {data?.arteris?.url && (
            <p className="page-subtitle" style={{ marginTop: 8 }}>
              URL: <code>{data.arteris.url}</code>
            </p>
          )}
          {data?.arteris?.platform && (
            <p className="page-subtitle" style={{ marginTop: 4 }}>
              Plataforma: <strong>{data.arteris.platform}</strong>
            </p>
          )}
        </div>
      </div>

      <div className="grid grid-4">
        <div className="card status-card">
          <h3 className="card-title">Mensagens hoje</h3>
          <div className="value">{loading ? '…' : data?.metrics?.messagesToday ?? 0}</div>
        </div>
        <div className="card status-card">
          <h3 className="card-title">Mensagens (total)</h3>
          <div className="value">{loading ? '…' : data?.metrics?.totalMessages ?? 0}</div>
        </div>
        <div className="card status-card">
          <h3 className="card-title">Conversas ativas hoje</h3>
          <div className="value">{loading ? '…' : data?.metrics?.activeToday ?? 0}</div>
        </div>
        <div className="card status-card">
          <h3 className="card-title">Contatos</h3>
          <div className="value">{loading ? '…' : data?.metrics?.totalContacts ?? 0}</div>
        </div>
      </div>

      {data?.serverTime && (
        <p className="page-subtitle" style={{ marginTop: 16 }}>
          Última atualização: {new Date(data.serverTime).toLocaleString('pt-BR')}
        </p>
      )}
    </div>
  );
}
