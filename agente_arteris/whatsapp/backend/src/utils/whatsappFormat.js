/**
 * Adapta Markdown do agente Arteris para texto legível no WhatsApp.
 */

function formatForWhatsApp(text) {
  if (!text) return '';

  let t = String(text);

  // Remove rodapé de provider (ex.: _(via groq)_)
  t = t.replace(/\n\n_\(via [^)]+\)_$/i, '');
  t = t.replace(/_\(via [^)]+\)_/gi, '');

  // **negrito** → *negrito* (WhatsApp)
  t = t.replace(/\*\*([^*]+)\*\*/g, '*$1*');

  // Tabelas markdown → linhas simples
  t = t.replace(/^\|(.+)\|$/gm, (line) => {
    const cells = line
      .split('|')
      .map((c) => c.trim())
      .filter(Boolean);
    if (cells.every((c) => /^-+$/.test(c))) return '';
    return cells.join(' · ');
  });

  // Cabeçalhos markdown
  t = t.replace(/^#{1,6}\s+/gm, '');

  return t.trim();
}

/** Limite seguro por parte (Evolution/iOS LID falha com blocos grandes). */
const DEFAULT_CHUNK_MAX_LEN = parseInt(process.env.WHATSAPP_CHUNK_MAX_LEN || '1200', 10);

/**
 * Divide mensagens longas respeitando parágrafos.
 * WhatsApp aceita ~4096, mas Evolution entrega mal acima de ~1200–1500 em contatos @lid.
 */
function splitWhatsAppMessages(text, maxLen = DEFAULT_CHUNK_MAX_LEN) {
  if (!text || text.length <= maxLen) return [text || ''];

  const chunks = [];
  const paragraphs = text.split('\n\n');
  let current = '';

  for (const paragraph of paragraphs) {
    const candidate = current ? `${current}\n\n${paragraph}` : paragraph;

    if (candidate.length <= maxLen) {
      current = candidate;
      continue;
    }

    if (current) {
      chunks.push(current.trim());
      current = '';
    }

    if (paragraph.length <= maxLen) {
      current = paragraph;
      continue;
    }

    for (let i = 0; i < paragraph.length; i += maxLen) {
      chunks.push(paragraph.slice(i, i + maxLen).trim());
    }
  }

  if (current) chunks.push(current.trim());
  return chunks.filter(Boolean);
}

module.exports = {
  formatForWhatsApp,
  splitWhatsAppMessages,
  DEFAULT_CHUNK_MAX_LEN,
};
