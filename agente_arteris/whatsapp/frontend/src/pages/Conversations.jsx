import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/client.js';
import { formatPhone, formatTime } from '../utils/format.js';
import Toast from '../components/Toast.jsx';

export default function Conversations() {
  const { contactId } = useParams();
  const navigate = useNavigate();

  const [items, setItems] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [conversation, setConversation] = useState(null);
  const [loadingConv, setLoadingConv] = useState(false);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [toast, setToast] = useState(null);
  const bodyRef = useRef(null);

  async function loadList() {
    try {
      const { data } = await api.get('/conversations');
      setItems(data.items || []);
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setLoadingList(false);
    }
  }

  async function loadConv(id) {
    setLoadingConv(true);
    try {
      const { data } = await api.get(`/conversations/${id}`);
      setConversation(data);
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setLoadingConv(false);
    }
  }

  useEffect(() => {
    loadList();
    const t = setInterval(loadList, 10000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    if (contactId) loadConv(contactId);
    else setConversation(null);
  }, [contactId]);

  useEffect(() => {
    if (bodyRef.current) {
      bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
    }
  }, [conversation]);

  async function sendManual(e) {
    e.preventDefault();
    if (!draft.trim() || !contactId) return;
    setSending(true);
    try {
      await api.post(`/conversations/${contactId}/reply`, { content: draft.trim() });
      setDraft('');
      await loadConv(contactId);
      await loadList();
      setToast({ type: 'ok', message: 'Mensagem enviada.' });
    } catch (err) {
      setToast({ type: 'bad', message: err.response?.data?.error || err.message });
    } finally {
      setSending(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Conversas</h1>
          <p className="page-subtitle">
            Histórico das conversas no WhatsApp com o agente especialista Arteris.
          </p>
        </div>
      </div>

      <div className="conv-layout">
        <aside className="conv-list">
          <div className="conv-list-header">
            <span>Contatos</span>
            <span className="page-subtitle">{items.length}</span>
          </div>
          <div className="conv-list-items">
            {loadingList && <div className="empty">Carregando…</div>}
            {!loadingList && items.length === 0 && (
              <div className="empty">
                <div className="empty-icon">✉</div>
                Nenhuma conversa ainda. Mensagens recebidas via Evolution API aparecerão aqui.
              </div>
            )}
            {items.map((c) => (
              <div
                key={c.contact_id}
                className={`conv-item ${String(c.contact_id) === String(contactId) ? 'active' : ''}`}
                onClick={() => navigate(`/conversas/${c.contact_id}`)}
              >
                <div className="conv-item-top">
                  <span className="conv-item-name">{c.name || 'Usuário'}</span>
                  <span className="conv-item-time">{formatTime(c.last_at)}</span>
                </div>
                <div className="conv-item-phone">{formatPhone(c.phone)}</div>
                <div className="conv-item-last">
                  {c.last_role === 'user' ? '' : '✓ '}
                  {c.last_message || 'Sem mensagens.'}
                </div>
              </div>
            ))}
          </div>
        </aside>

        <section className="chat">
          {!contactId && (
            <div className="empty" style={{ margin: 'auto' }}>
              <div className="empty-icon">←</div>
              Selecione uma conversa para visualizar.
            </div>
          )}

          {contactId && conversation && (
            <>
              <div className="chat-header">
                <div>
                  <div className="chat-header-name">{conversation.contact.name || 'Usuário'}</div>
                  <div className="chat-header-phone">{formatPhone(conversation.contact.phone)}</div>
                </div>
                <button className="btn btn-secondary" onClick={() => loadConv(contactId)}>
                  Atualizar
                </button>
              </div>

              <div className="chat-body" ref={bodyRef}>
                {loadingConv && <div className="empty">Carregando…</div>}
                {!loadingConv && conversation.messages.length === 0 && (
                  <div className="empty">Ainda não há mensagens.</div>
                )}
                {conversation.messages.map((m) => (
                  <div key={m.id} className={`bubble ${m.role}`}>
                    {m.content}
                    <div className="bubble-meta">
                      {m.role === 'assistant' && 'IA · '}
                      {m.role === 'manual' && 'Operador · '}
                      {formatTime(m.created_at)}
                    </div>
                  </div>
                ))}
              </div>

              <form className="chat-footer" onSubmit={sendManual}>
                <input
                  type="text"
                  placeholder="Resposta manual (enviada pelo WhatsApp)…"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  disabled={sending}
                />
                <button className="btn" type="submit" disabled={sending || !draft.trim()}>
                  {sending ? <span className="loader" /> : 'Enviar'}
                </button>
              </form>
            </>
          )}
        </section>
      </div>

      <Toast message={toast?.message} type={toast?.type} onDismiss={() => setToast(null)} />
    </div>
  );
}
