# Deploy MVP — Arteris (100% gratuito)

Guia passo a passo para hospedar **toda** a stack online sem custo inicial, mantendo Evolution API e sessão WhatsApp o mais persistente possível.

## Arquitetura em produção

```
┌─────────────────────────────────────────────────────────────────────────┐
│  Vercel          arteris-web (Next.js)     https://arteris-web.vercel.app │
│       │ proxy /api/* ───────────────────────────────────────────────┐   │
└───────┼─────────────────────────────────────────────────────────────┼───┘
        │                                                             │
        ▼                                                             ▼
┌───────────────────┐    ┌──────────────────────────────────────────────┐
│  Render           │    │  Railway (rede privada + volumes)             │
│  arteris-api      │◄───│  whatsapp-bridge ──► evolution-api ──► postgres │
│  (FastAPI Docker) │    │       ▲                                         │
└───────────────────┘    │  painel (Netlify/Vercel static) ──────────────┘
                         └──────────────────────────────────────────────┘
```

| Componente | Plataforma | Repositório / path | URL pública (exemplo) |
|------------|------------|--------------------|------------------------|
| **arteris-web** | Vercel | `agente_arteris/web` | `https://arteris-web.vercel.app` |
| **arteris-api** | Render | `agente_arteris/Dockerfile.api` (contexto: raiz `ARTERIS/`) | `https://arteris-api.onrender.com` |
| **whatsapp-panel** | Netlify ou Vercel | `agente_arteris/whatsapp/frontend` | `https://arteris-wa-panel.netlify.app` |
| **whatsapp-bridge** | Railway | `agente_arteris/whatsapp/backend/Dockerfile` | `https://whatsapp-bridge-production.up.railway.app` |
| **evolution-api** | Railway | imagem `evoapicloud/evolution-api:v2.3.7` | interno (`evolution-api.railway.internal:8080`) |
| **evolution-postgres** | Railway | plugin PostgreSQL | interno |

---

## Limitações honestas (leia antes de começar)

| Expectativa | Realidade no tier gratuito |
|-------------|----------------------------|
| **100% grátis para sempre** | Render Free e Railway Free têm limites (sleep, créditos, disco). Funciona para MVP/demo, não para SLA de produção. |
| **Sessão WhatsApp sempre ativa** | Exige processo **sempre ligado** + **volume persistente** (`/evolution/instances`). Railway Free pode hibernar após inatividade → risco de desconexão. |
| **Sem re-scan do QR** | Possível **se** os volumes sobreviverem a redeploys e o serviço não dormir. Primeira conexão **sempre** exige QR. |
| **Cold start da API** | Render Free desliga após ~15 min sem tráfego; 1ª requisição pode levar 30–90 s (modelos ML). |
| **Chat via proxy Vercel** | Hobby limita ~10 s por requisição serverless. Respostas longas do agente podem falhar pelo proxy — veja [workaround](#workaround-timeout-do-chat-no-vercel). |

**Recomendação MVP:** Railway Free com **volume 0,5 GB** nos serviços `evolution-api` e `whatsapp-bridge`, **serverless desligado** (processo contínuo) nos três serviços WA. Se a sessão cair com frequência, alternativa híbrida: Evolution + bridge num VPS barato (~R$ 25/mês) e manter Vercel + Render grátis para web/API.

---

## Ordem de deploy (obrigatória)

1. **Render** — `arteris-api` (demais serviços dependem da URL pública da API)
2. **Railway** — Postgres → Evolution API → whatsapp-bridge (com volumes)
3. **Vercel** — `arteris-web` (precisa de `API_INTERNAL_URL` apontando para Render)
4. **Netlify/Vercel** — painel WhatsApp (`VITE_API_URL` = URL pública do bridge)
5. **QR + webhook** — conectar WhatsApp e apontar Evolution → bridge
6. **Teste E2E** — checklist no final

---

## Tabela de variáveis de ambiente

### arteris-api (Render)

| Variável | Obrigatória | Exemplo produção | Onde configurar |
|----------|-------------|------------------|-----------------|
| `GROQ_API_KEY` | Recomendada | `gsk_...` | Render → Environment |
| `GROQ_MODEL` | Não | `llama-3.3-70b-versatile` | Render |
| `XAI_API_KEY` | Não | — | Render |
| `OLLAMA_BASE_URL` | Não | — | Render |

> Dados ML e `dados_brutos` vão **dentro da imagem Docker** (`COPY . /app`). Não é preciso volume extra no Render para o MVP.

### arteris-web (Vercel)

| Variável | Obrigatória | Exemplo produção | Notas |
|----------|-------------|------------------|-------|
| `API_INTERNAL_URL` | **Sim** | `https://arteris-api.onrender.com` | Usada nos **rewrites** do `next.config.js` (build + runtime). Defina em Production **antes** do 1º deploy. |
| `NEXT_PUBLIC_API_URL` | Recomendada | `https://arteris-api.onrender.com` | SSR no servidor Next chama a API diretamente (`lib/api.ts`). Use a mesma URL do Render. |

### whatsapp-bridge (Railway)

| Variável | Obrigatória | Exemplo produção | Notas |
|----------|-------------|------------------|-------|
| `PORT` | Sim | `3001` | Railway injeta `PORT`; o bridge já lê `process.env.PORT`. |
| `NODE_ENV` | Sim | `production` | |
| `EVOLUTION_API_URL` | Sim | `http://evolution-api.railway.internal:8080` | URL **privada** Railway entre serviços |
| `EVOLUTION_API_KEY` | Sim | `(mesma key em todos os serviços WA)` | Gere com `openssl rand -hex 32` |
| `INSTANCE_NAME` | Sim | `arteris` | |
| `ARTERIS_API_URL` | Sim | `https://arteris-api.onrender.com` | URL **pública** do Render |
| `HISTORY_WINDOW` | Não | `10` | |
| `DB_PATH` | Sim | `/app/data/whatsapp.sqlite` | Montar volume em `/app/data` |

### evolution-api (Railway)

| Variável | Exemplo | Notas |
|----------|---------|-------|
| `SERVER_TYPE` | `http` | |
| `SERVER_PORT` | `8080` | |
| `AUTHENTICATION_API_KEY` | `(igual EVOLUTION_API_KEY)` | |
| `DATABASE_ENABLED` | `true` | |
| `DATABASE_PROVIDER` | `postgresql` | |
| `DATABASE_CONNECTION_URI` | `postgresql://user:pass@postgres.railway.internal:5432/railway` | Use credenciais do plugin Postgres Railway |
| `DATABASE_CONNECTION_CLIENT_NAME` | `evolution_arteris` | |
| `DATABASE_SAVE_DATA_INSTANCE` | `true` | |
| `CACHE_REDIS_ENABLED` | `false` | |
| `CACHE_LOCAL_ENABLED` | `true` | |
| `LANGUAGE` | `pt-BR` | |
| `WEBHOOK_GLOBAL_ENABLED` | `false` | Webhook por instância (bridge) |

**Volumes Railway (crítico para sessão WA):**

| Serviço | Mount path | Conteúdo |
|---------|------------|----------|
| evolution-api | `/evolution/instances` | Sessão Baileys |
| evolution-api | `/evolution/store` | Store Evolution |
| whatsapp-bridge | `/app/data` | SQLite + QR codes |

### whatsapp-panel (Netlify / Vercel — build time)

| Variável | Obrigatória | Exemplo |
|----------|-------------|---------|
| `VITE_API_URL` | **Sim** | `https://whatsapp-bridge-production.up.railway.app` |

> `VITE_*` é embutida no bundle no **build**. Alterou a URL do bridge → **rebuild** do painel.

### Arquivo local de referência

Copie `whatsapp/.env.production.example` para anotar URLs após o deploy (não commitar valores reais).

---

## 1. Render — arteris-api

### Pré-requisitos

- Conta [Render](https://render.com) + repositório GitHub conectado
- `GROQ_API_KEY` em [console.groq.com](https://console.groq.com) (grátis)

### Passos

- [ ] No Render: **New → Blueprint** (ou Web Service manual)
- [ ] Se usar Blueprint: aponte para `agente_arteris/render.yaml` no repositório
- [ ] Confirme **Docker context** = raiz do repo `ARTERIS/` (pai de `agente_arteris/`)
- [ ] Dockerfile: `agente_arteris/Dockerfile.api`
- [ ] Plano: **Free**
- [ ] Health check path: `/docs`
- [ ] No passo do Blueprint, preencha `GROQ_API_KEY` quando o Render pedir (`sync: false` no `render.yaml` — **sem essa key o agente/chat não responde**)
- [ ] Deploy e aguarde build (~5–15 min na 1ª vez)
- [ ] Anote a URL: `https://arteris-api.onrender.com`
- [ ] Teste: `curl -s https://arteris-api.onrender.com/docs | head`

### render.yaml (já no repo)

O arquivo `agente_arteris/render.yaml` declara o serviço. Ao criar o Blueprint, o Render pede confirmação das variáveis secretas.

---

## 2. Railway — Postgres + Evolution + Bridge

### Pré-requisitos

- Conta [Railway](https://railway.app) + GitHub
- Gere uma API key Evolution: `openssl rand -hex 32`

### 2.1 PostgreSQL

- [ ] Novo projeto Railway → **Add PostgreSQL**
- [ ] Anote `DATABASE_URL` (host interno termina em `.railway.internal`)

### 2.2 evolution-api

- [ ] **New Service** → Deploy from Docker image: `evoapicloud/evolution-api:v2.3.7`
- [ ] **Networking:** gere domínio público antes das variáveis
- [ ] Variables: tabela acima + **`PORT=8080`**, **`SERVER_URL=https://SEU-DOMINIO.up.railway.app`**, `DATABASE_CONNECTION_URI=${{Postgres.DATABASE_URL}}`
- [ ] Colar bloco completo em [`whatsapp/RAILWAY_PASTE.md`](whatsapp/RAILWAY_PASTE.md)
- [ ] **Volume** 0,5 GB → mount `/evolution` (cobre `instances` + `store`)
- [ ] Desative **Serverless** / mantenha réplicas mínimas 1 (processo contínuo)
- [ ] Networking: anote hostname privado (ex.: `evolution-api.railway.internal`)

### 2.3 whatsapp-bridge

- [ ] **New Service** → GitHub repo → **Root Directory:** `agente_arteris/whatsapp/backend`
- [ ] Builder: Dockerfile (ou use `railway.toml` já no backend)
- [ ] Variables:

```env
NODE_ENV=production
EVOLUTION_API_URL=http://evolution-api.railway.internal:8080
EVOLUTION_API_KEY=<sua-key>
INSTANCE_NAME=arteris
ARTERIS_API_URL=https://arteris-api.onrender.com
DB_PATH=/app/data/whatsapp.sqlite
HISTORY_WINDOW=10
```

- [ ] **Volume** 0,5 GB → mount `/app/data`
- [ ] Gere domínio público: `https://whatsapp-bridge-production.up.railway.app`
- [ ] Teste: `curl -s https://SEU-BRIDGE/api/health`

### 2.4 Dependências entre serviços

Ordem de start: Postgres → evolution-api (healthy) → bridge.

No bridge, `depends_on` do Docker local vira configuração manual no Railway (redeploy bridge após Evolution estar up).

---

## 3. Vercel — arteris-web

### Passos

- [ ] [vercel.com](https://vercel.com) → Import Git repository
- [ ] **Root Directory:** `agente_arteris/web`
- [ ] Framework: Next.js (auto-detectado)
- [ ] Environment Variables (Production):

```env
API_INTERNAL_URL=https://arteris-api.onrender.com
NEXT_PUBLIC_API_URL=https://arteris-api.onrender.com
```

- [ ] Deploy
- [ ] Teste: abra `https://SEU-PROJETO.vercel.app/apresentacao`
- [ ] Teste API via proxy: `curl -s https://SEU-PROJETO.vercel.app/api/dashboard | head`

### Rewrites / proxy

Os rewrites estão em `web/next.config.js` (não é necessário `vercel.json` extra). O frontend chama `/api/*` no mesmo domínio; o Next encaminha para `API_INTERNAL_URL`.

### Workaround timeout do chat no Vercel

Se `/agente` falhar com timeout no plano Hobby, opções:

1. Aquecer a API Render antes (`curl /docs`) e tentar perguntas curtas
2. Chamar a API Render direto no browser (CORS já permite `*` no FastAPI) — exige expor `NEXT_PUBLIC_API_URL` no client (ajuste futuro em `lib/api.ts`)
3. Upgrade Vercel Pro (timeout maior) ou mover só o chat para chamar Render diretamente

---

## 4. Painel WhatsApp — Netlify ou Vercel

### Opção A — Netlify (recomendado para SPA)

- [ ] [netlify.com](https://netlify.com) → Import repo
- [ ] O `netlify.toml` em `whatsapp/frontend/` define build e redirects SPA
- [ ] **Base directory:** `agente_arteris/whatsapp/frontend`
- [ ] Build command: `npm run build`
- [ ] Publish: `dist`
- [ ] Env de build: `VITE_API_URL=https://SEU-BRIDGE.up.railway.app`
- [ ] Deploy → anote URL do painel

### Opção B — Vercel (static)

- [ ] Root Directory: `agente_arteris/whatsapp/frontend`
- [ ] Framework: Vite
- [ ] Env: `VITE_API_URL=https://SEU-BRIDGE.up.railway.app`
- [ ] O `vercel.json` no frontend cuida do fallback SPA

---

## 5. Webhook Evolution → Bridge

URL pública do webhook (substitua pelo domínio Railway do bridge):

```
https://whatsapp-bridge-production.up.railway.app/api/webhook/evolution
```

### Configurar via API (após Evolution e bridge no ar)

```bash
export EVOLUTION_API_URL="https://SUA-EVOLUTION-PUBLICA.up.railway.app"  # ou URL pública se expôs a Evolution
export EVOLUTION_API_KEY="sua-key"
export INSTANCE_NAME="arteris"
export WEBHOOK_URL="https://SEU-BRIDGE.up.railway.app/api/webhook/evolution"

curl -s -X POST "${EVOLUTION_API_URL}/webhook/set/${INSTANCE_NAME}" \
  -H "apikey: ${EVOLUTION_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "{\"webhook\":{\"url\":\"${WEBHOOK_URL}\",\"enabled\":true,\"events\":[\"MESSAGES_UPSERT\"]}}"
```

> Em produção, a Evolution pode ficar **só na rede privada** Railway. Nesse caso, configure o webhook a partir de um one-off shell no serviço evolution-api ou exponha temporariamente um domínio público só para setup.

Eventos necessários: `MESSAGES_UPSERT`.

---

## 6. Scan QR Code (primeira conexão)

```bash
cd agente_arteris/whatsapp
cp .env.production.example .env   # preencha URLs reais — NÃO commitar

# Se Evolution tiver URL pública temporária:
export EVOLUTION_API_URL="https://..."
export EVOLUTION_API_KEY="..."
export INSTANCE_NAME="arteris"

./scripts/connect-whatsapp.sh
```

Alternativas:

- Painel Evolution Manager (se expuser porta 8080)
- `GET /instance/connect/arteris` com header `apikey`
- QR salvo em `whatsapp/data/qrcode-arteris.png` (com volume no bridge, persiste no redeploy)

**Re-scan:** só necessário se volumes forem apagados ou sessão expirar (hibernação prolongada, ban, troca de número).

---

## 7. Checklist teste E2E

| # | Teste | Comando / ação | Esperado |
|---|-------|----------------|----------|
| 1 | API viva | `curl https://arteris-api.onrender.com/docs` | HTML Swagger |
| 2 | Dashboard proxy | `curl https://arteris-web.vercel.app/api/dashboard` | JSON com KPIs |
| 3 | Bridge health | `curl https://SEU-BRIDGE/api/health` | `{"status":"ok"}` ou similar |
| 4 | Bridge → API | `curl https://SEU-BRIDGE/api/dashboard/status` | Status Arteris + WhatsApp |
| 5 | Painel | Abrir URL Netlify/Vercel | Dashboard WA carrega |
| 6 | Webhook | Enviar mensagem WA para o número conectado | Bridge loga mensagem; resposta do agente |
| 7 | Agente web | `/agente` → pergunta sobre trechos críticos | Resposta Groq/local |
| 8 | Prompt tester | Painel → Testador | Resposta sem WhatsApp |

Pergunta sugerida no WhatsApp: *"Quais são os 5 trechos mais críticos?"*

---

## Alternativa híbrida (sessão WA mais estável)

| Componente | Onde | Custo |
|------------|------|-------|
| arteris-web | Vercel Free | R$ 0 |
| arteris-api | Render Free | R$ 0 |
| whatsapp-panel | Netlify Free | R$ 0 |
| evolution + bridge + postgres | VPS 1 GB (Hetzner, Oracle Free, etc.) | R$ 0–25/mês |

No VPS, use `agente_arteris/whatsapp/docker-compose.yml` com `ARTERIS_API_URL=https://arteris-api.onrender.com` e volumes locais em `./data/`.

---

## Troubleshooting

| Sintoma | Causa provável | Ação |
|---------|----------------|------|
| Web `/api/*` 502 | API Render dormindo ou URL errada em `API_INTERNAL_URL` | Aqueça `/docs`; confira env no Vercel e **redeploy** após alterar |
| Chat timeout no Vercel | Limite 10 s Hobby | Ver workaround acima |
| WA não responde | Webhook não configurado | Refaça `webhook/set` |
| QR pedido de novo | Volume apagado ou serviço hibernou | Remonte volume; desative sleep no Railway |
| Painel não carrega dados | `VITE_API_URL` errada no build | Rebuild com URL correta do bridge |
| Bridge não acha API | `ARTERIS_API_URL` localhost | Use URL pública Render |

---

## Próximos passos após MVP

- Domínio customizado (Vercel/Netlify/Railway)
- Monitoramento (UptimeRobot gratuito) para evitar cold start surpresa
- Backup periódico dos volumes Evolution (`/evolution/instances`)
- CI: GitHub Actions só para lint/build (deploy continua via integração nativa das plataformas)

---

## Referências no repositório

| Arquivo | Função |
|---------|--------|
| `agente_arteris/render.yaml` | Blueprint Render da API (`PORT=8001`, `GROQ_API_KEY` manual) |
| `agente_arteris/scripts/docker-build-all.sh` | Valida build das 4 imagens antes do deploy |
| `agente_arteris/whatsapp/backend/railway.toml` | Config Railway do bridge |
| `agente_arteris/web/next.config.js` | Proxy `/api` → `API_INTERNAL_URL` |
| `agente_arteris/whatsapp/frontend/netlify.toml` | Build + SPA Netlify |
| `agente_arteris/whatsapp/frontend/vercel.json` | SPA Vercel |
| `agente_arteris/whatsapp/.env.production.example` | Template URLs produção |
| `agente_arteris/docker-compose.yml` | Stack completa local / VPS |
