import { useState } from 'react';
import api from '../api/client.js';
import Toast from '../components/Toast.jsx';

const EXEMPLOS = [
  'Quais são os 5 trechos mais críticos da BR-101/RJ?',
  'Por que o km 295-300 foi priorizado?',
  'Quais sensores IoT devo instalar no km 120-125?',
  'Qual o impacto de investir R$ 5 milhões?',
];

export default function PromptTester() {
  const [message, setMessage] = useState(EXEMPLOS[0]);
  const [reply, setReply] = useState('');
  const [provider, setProvider] = useState('');
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);

  async function run() {
    if (!message.trim()) return;
    setLoading(true);
    setReply('');
    setProvider('');
    try {
      const { data } = await api.post('/prompt-tester', { message: message.trim() });
      setReply(data.reply);
      setProvider(data.provider || '');
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Testador do Agente</h1>
          <p className="page-subtitle">
            Simule perguntas ao agente Arteris sem enviar pelo WhatsApp.
          </p>
        </div>
      </div>

      <div className="tester">
        <div className="card">
          <h3 className="card-title">Pergunta</h3>

          <div className="field">
            <label>Mensagem do usuário</label>
            <textarea
              rows={6}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
            />
          </div>

          <div className="field" style={{ marginBottom: 12 }}>
            <label>Exemplos rápidos</label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {EXEMPLOS.map((ex) => (
                <button
                  key={ex}
                  type="button"
                  className="btn btn-secondary"
                  style={{ textAlign: 'left', fontWeight: 500 }}
                  onClick={() => setMessage(ex)}
                >
                  {ex}
                </button>
              ))}
            </div>
          </div>

          <button className="btn" onClick={run} disabled={loading || !message.trim()}>
            {loading ? <span className="loader" /> : 'Consultar agente'}
          </button>
        </div>

        <div className="card">
          <h3 className="card-title">Resposta do agente</h3>
          <div className="tester-reply">
            {loading && 'Consultando modelos ML e dados da BR-101/RJ…'}
            {!loading && reply && (
              <>
                {reply}
                {provider && (
                  <p className="page-subtitle" style={{ marginTop: 12 }}>
                    Provedor: <strong>{provider}</strong>
                  </p>
                )}
              </>
            )}
            {!loading && !reply && (
              <span className="page-subtitle">
                A resposta aparecerá aqui após clicar em &quot;Consultar agente&quot;.
              </span>
            )}
          </div>
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onDismiss={() => setToast(null)} />
    </div>
  );
}
