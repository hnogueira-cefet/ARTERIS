"use client";

import { useState } from "react";
import { Send, Trash2, X } from "lucide-react";
import { api } from "@/lib/api";

const MENSAGEM_INICIAL =
  "Olá! Sou o Especialista em Rodovias Inteligentes da Arteris. Pergunte sobre trechos, investimentos, Machine Learning ou ESG.";

function WhatsAppIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 43 44" fill="none" aria-hidden="true">
      <path
        d="M1.13284 42.0751C1.03784 42.4852 1.15601 42.9189 1.45955 43.2159C1.6843 43.4398 1.98089 43.56 2.28903 43.56C2.39098 43.56 2.49061 43.5482 2.58561 43.5246L12.2364 40.972C15.0308 42.2943 18.0129 42.9637 21.1221 42.9637C32.7653 42.9637 42.24 33.3282 42.24 21.4818C42.24 9.63792 32.7612 0 21.1179 0C9.47465 0 0 9.63792 0 21.4818C0 25.5735 1.12607 29.531 3.26936 32.9649L1.13284 42.0751ZM11.7333 11.9178L13.2626 10.4399C13.8441 9.87897 14.764 9.90255 15.3155 10.4941L18.7609 14.1875C19.3124 14.7792 19.2892 15.7148 18.7076 16.2758L17.2015 17.7372C17.2015 17.7372 15.2088 18.9557 19.3842 23.0592L19.5557 23.2454C23.3695 27.6978 24.6694 25.7368 24.6694 25.7368L26.1755 24.2754C26.7571 23.7145 27.6769 23.738 28.2284 24.3296L31.6159 27.957C32.1674 28.5486 32.1442 29.4843 31.5626 30.0453L30.0334 31.5231C28.8656 32.6521 27.2274 33.1707 25.6495 32.8383C23.5086 32.3928 20.3041 30.8466 16.0035 26.4955C16.0869 26.5921 16.1703 26.6817 16.2537 26.7854L15.7324 26.2292C15.8204 26.3258 15.9108 26.4106 15.9988 26.5002C11.9486 21.9135 10.5954 18.5783 10.2687 16.3814C10.037 14.748 10.5655 13.0468 11.7333 11.9178Z"
        fill="currentColor"
      />
    </svg>
  );
}

export default function ChatAgent({ embedded = false }: { embedded?: boolean }) {
  const [open, setOpen] = useState(embedded);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<{ role: "user" | "assistant"; text: string }[]>([
    { role: "assistant", text: MENSAGEM_INICIAL },
  ]);

  function limpar() {
    if (loading) return;
    setInput("");
    setMessages([{ role: "assistant", text: MENSAGEM_INICIAL }]);
  }

  async function send(text?: string) {
    const pergunta = (text || input).trim();
    if (!pergunta || loading) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: pergunta }]);
    setLoading(true);
    try {
      const res = await api.chat(pergunta);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          text: res.resposta + (res.provider !== "local" ? `\n\n_(via ${res.provider})_` : ""),
        },
      ]);
    } catch (err) {
      const msg =
        err instanceof Error && err.name === "AbortError"
          ? "A resposta demorou muito. O backend pode estar carregando os modelos ML — tente novamente em 30 segundos."
          : "Não consegui contactar a API. Execute: ./agente_arteris/scripts/start.sh";
      setMessages((m) => [...m, { role: "assistant", text: msg }]);
    } finally {
      setLoading(false);
      if (!embedded) setOpen(true);
    }
  }

  const panel = (
    <div
      className={`flex flex-col border border-[#d7d7d7] bg-white ${
        embedded ? "h-full rounded-[5px]" : "h-[32rem] w-96 rounded-[5px] shadow-2xl"
      }`}
    >
      <div className="flex items-center justify-between border-b border-[#d7d7d7] bg-[#e7edf4] px-4 py-3">
        <div>
          <p className="font-semibold text-black">Agente IA Especialista</p>
          <p className="text-xs text-[#474f60]">Explicações para não especialistas</p>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={limpar}
            disabled={loading || messages.length <= 1}
            className="rounded-lg p-1.5 text-[#474f60] hover:bg-white disabled:opacity-30"
            aria-label="Limpar conversa"
            title="Limpar conversa"
          >
            <Trash2 size={18} />
          </button>
          {!embedded && (
            <button
              onClick={() => setOpen(false)}
              className="rounded-lg p-1.5 text-[#474f60] hover:text-black"
            >
              <X size={18} />
            </button>
          )}
        </div>
      </div>
      <div className="chat-scroll flex-1 space-y-3 overflow-y-auto p-4">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-lg px-3 py-2 text-sm leading-relaxed ${
              m.role === "user"
                ? "ml-8 bg-arteris-green/10 text-black"
                : "mr-4 bg-[#e7edf4] text-black"
            }`}
          >
            {m.text.split("\n").map((line, j) => (
              <p key={j} className={j > 0 ? "mt-2" : ""}>
                {line.replace(/\*\*(.*?)\*\*/g, "$1")}
              </p>
            ))}
          </div>
        ))}
        {loading && <p className="animate-pulse text-xs text-[#474f60]">Analisando dados ML...</p>}
      </div>
      <div className="border-t border-[#d7d7d7] p-3">
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Pergunte sobre trechos, investimentos ou ESG..."
            className="flex-1 rounded-full border border-[#003927] px-4 py-2 text-sm outline-none focus:border-arteris-green"
          />
          <button
            onClick={() => send()}
            disabled={loading}
            className="rounded-full bg-arteris-green px-3 py-2 text-white hover:bg-[#007a54] disabled:opacity-50"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );

  if (embedded) return panel;

  return (
    <>
      {open && <div className="fixed bottom-24 right-6 z-50">{panel}</div>}
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="agent-float"
        aria-label="Abrir agente IA"
        title="Abrir agente IA"
      >
        <WhatsAppIcon />
      </button>
    </>
  );
}
