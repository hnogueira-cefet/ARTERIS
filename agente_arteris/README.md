# Arteris Smart Sustainable Highways — Plataforma Web Interativa

Plataforma de apresentação corporativa com **5 módulos + agente IA**, integrada aos modelos ML e dados históricos da BR-101/RJ.

## Módulos

| Módulo | Rota | Descrição |
|--------|------|-----------|
| Apresentação | `/apresentacao` | Roteiro guiado da demo |
| Dashboard ESG | `/dashboard` | KPIs executivos + gráficos |
| Mapa Inteligente | `/mapa` | Leaflet · 65 segmentos coloridos |
| Predição de Riscos | `/riscos` | Ranking ML + probabilidades |
| Simulador | `/simulador` | Impacto de investimentos |
| ESG & ODS | `/esg` | Metas sustentabilidade |
| Agente IA | `/agente` | Chat especialista |
| WhatsApp | `whatsapp/` (bridge) | Agente IA via Evolution API |

## Quick start

```bash
cd ARTERIS
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r machine_learning/requirements.txt
pip install -r agente_arteris/backend/requirements.txt

# Treinar modelos (1ª vez)
python -m machine_learning.src.models.train_all

# Configurar LLM gratuito (opcional — Groq)
cp agente_arteris/.env.example agente_arteris/.env
# Edite GROQ_API_KEY em https://console.groq.com

# Terminal 1 — Backend
uvicorn agente_arteris.backend.main:app --host 127.0.0.1 --port 8001 --reload

# Terminal 2 — Frontend
cd agente_arteris/web && npm install && npm run dev
```

Abra: **http://localhost:3000/apresentacao**

Ou use o script único:

```bash
chmod +x agente_arteris/scripts/start.sh
./agente_arteris/scripts/start.sh
```

## Agente IA — provedores gratuitos

| Provedor | Variável | Custo |
|----------|----------|-------|
| **Groq + Llama 3.3** (recomendado) | `GROQ_API_KEY` | Gratuito |
| **Ollama** (local) | `OLLAMA_BASE_URL` | Gratuito |
| **xAI Grok** | `XAI_API_KEY` | Pago |
| **Modo local** | — | Fallback rule-based + ML |

Sem API key, o agente usa o motor local com dados reais dos modelos.

## WhatsApp (Evolution API)

O módulo `whatsapp/` conecta o agente IA ao WhatsApp via Evolution API + painel admin.

```bash
# Terminal 1 — Backend Arteris (já em execução)
uvicorn agente_arteris.backend.main:app --host 127.0.0.1 --port 8001 --reload

# Terminal 2 — Bridge WhatsApp
cd agente_arteris/whatsapp/backend && npm install && npm run dev

# Terminal 3 — Painel (opcional)
cd agente_arteris/whatsapp/frontend && npm install && npm run dev
```

Painel: **http://localhost:5174** · Webhook: `http://SEU_HOST:3001/api/webhook/evolution`

Detalhes: [whatsapp/README.md](whatsapp/README.md)

## Arquitetura

```
Next.js (3000) → FastAPI Gateway (8001) → machine_learning/
                      ├── Dashboard KPIs
                      ├── GeoJSON mapa
                      ├── Simulador
                      └── Agente LLM + contexto ML
```

## Demo para entrevista (5 min)

1. `/apresentacao` — visão geral
2. `/dashboard` — KPIs ESG
3. `/mapa` — clique km 295-300
4. `/simulador` — R$ 5 milhões
5. Botão chat — *"Por que o km 295-300 foi priorizado?"*

## Stack

- **Frontend:** Next.js 14, Tailwind, Leaflet, Recharts
- **Backend:** FastAPI, pandas, httpx
- **ML:** XGBoost, CatBoost, SHAP (pacote `machine_learning/`)
- **Mapa:** OpenStreetMap (Carto dark) — sem token Mapbox necessário
