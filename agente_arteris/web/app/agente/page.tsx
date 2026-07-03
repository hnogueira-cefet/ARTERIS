import ChatAgent from "@/components/ChatAgent";

export default function AgentePage() {
  return (
    <div className="mx-auto flex h-[calc(100vh-12rem)] max-w-3xl flex-col">
      <header className="mb-4">
        <h1 className="page-title">Agente de IA Especialista</h1>
        <p className="page-subtitle">
          Integrado aos modelos ML e dados históricos · Groq/Llama, Grok ou modo local
        </p>
      </header>
      <div className="min-h-0 flex-1">
        <ChatAgent embedded />
      </div>
    </div>
  );
}
