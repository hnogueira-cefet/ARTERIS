# Arteris SSH — Agente IA no WhatsApp

Bridge que conecta o **WhatsApp** (via Evolution API) ao **agente especialista Arteris** (`POST /api/chat` do FastAPI), com painel administrativo para monitorar conversas.

Baseado no blueprint do projeto [doce-rx-agent](https://github.com/) — canal WhatsApp desacoplado da inteligência, que permanece no backend Python com modelos ML, ESG e dados da BR-101/RJ.

## Arquitetura

```
WhatsApp → Evolution API → Bridge Node (3001) → FastAPI Arteris (8001) → machine_learning/
                ↑                    ↓
           Painel React (5174)    SQLite (histórico)
```

## Quick start (local)

### 1. Subir o backend Arteris (obrigatório)

```bash
cd ARTERIS
source .venv/bin/activate
uvicorn agente_arteris.backend.main:app --host 127.0.0.1 --port 8001 --reload
```

### 2. Subir o bridge WhatsApp

```bash
cd agente_arteris/whatsapp
cp .env.example .env
# Edite EVOLUTION_API_KEY e INSTANCE_NAME

cd backend && npm install && npm run dev
```

### 3. Painel admin (opcional)

```bash
cd agente_arteris/whatsapp/frontend
npm install && npm run dev
```

Abra: **http://localhost:5174**

## Quick start (Docker)

```bash
cd agente_arteris/whatsapp
cp .env.example .env
# Configure EVOLUTION_API_KEY, INSTANCE_NAME
# ARTERIS_API_URL=http://host.docker.internal:8001 (Mac/Windows)

docker compose up -d --build
```

- Evolution API: http://localhost:8080
- Bridge: http://localhost:3001
- Painel: http://localhost:5174
- Webhook Evolution: `http://SEU_HOST:3001/api/webhook/evolution`

> O backend Arteris (porta 8001) deve estar rodando no host ou em outro container.

## Variáveis de ambiente

| Variável | Descrição |
|----------|-----------|
| `EVOLUTION_API_URL` | URL da Evolution API |
| `EVOLUTION_API_KEY` | API key global |
| `INSTANCE_NAME` | Nome da instância WhatsApp |
| `ARTERIS_API_URL` | URL do FastAPI (padrão `http://127.0.0.1:8001`) |
| `HISTORY_WINDOW` | Mensagens de contexto enviadas ao agente (padrão 10) |
| `GROQ_API_KEY` | Configurar no `.env` raiz do ARTERIS (não neste bridge) |

## Endpoints

| Método | Rota | Função |
|--------|------|--------|
| POST | `/api/webhook/evolution` | Webhook da Evolution API |
| GET | `/api/dashboard/status` | Status WhatsApp + Arteris + métricas |
| GET | `/api/conversations` | Lista de conversas |
| POST | `/api/prompt-tester` | Testar agente sem WhatsApp |
| GET/PUT | `/api/settings` | Configurações |

## Fluxo de mensagem

1. Usuário envia mensagem no WhatsApp
2. Evolution chama `POST /api/webhook/evolution`
3. Bridge salva no SQLite e monta contexto da conversa
4. Bridge chama `POST {ARTERIS_API_URL}/api/chat` com a pergunta
5. Arteris monta contexto ML (trechos, KPIs, ESG) e responde via Groq/local
6. Bridge formata para WhatsApp e envia via Evolution

## Exemplos de perguntas

- "Quais são os 5 trechos mais críticos?"
- "Por que o km 295-300 foi priorizado?"
- "Quais sensores IoT instalar no km 120-125?"
- "Qual o impacto de investir R$ 5 milhões?"

## Estrutura

```
whatsapp/
├── backend/          # Bridge Node.js + Evolution
├── frontend/         # Painel React admin
├── data/             # SQLite + volumes Evolution (runtime)
├── docker-compose.yml
└── .env.example
```
