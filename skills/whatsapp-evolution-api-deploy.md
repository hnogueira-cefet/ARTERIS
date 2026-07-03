# Skill: Agente WhatsApp Arteris com Evolution API

Guia completo para implantar e operar o agente WhatsApp da Arteris usando **Evolution API**, **whatsapp-bridge** (Node/Express) e **arteris-api** (FastAPI/Groq). Documenta o caminho validado em produção em **3 de julho de 2026**, incluindo armadilhas encontradas e correções que levaram ao estado **funcionando end-to-end** (mensagem curta e resposta longa entregues no iPhone via `@lid`).

---

## 1. Visão geral da arquitetura

O fluxo de uma mensagem WhatsApp percorre quatro camadas: Evolution API (Baileys), bridge Node, API FastAPI e LLM Groq.

```mermaid
sequenceDiagram
    participant U as Celular usuário
    participant WA as WhatsApp (Baileys)
    participant EVO as Evolution API (Railway)
    participant BR as whatsapp-bridge (Railway)
    participant API as arteris-api (Render)
    participant LLM as Groq

    U->>WA: Mensagem de texto
    WA->>EVO: messages.upsert
    EVO->>BR: POST /api/webhook/evolution
    BR->>API: POST /api/chat { pergunta }
    API->>LLM: Gera resposta
    LLM-->>API: Texto
    API-->>BR: { resposta, provider }
    BR->>BR: formatForWhatsApp + splitWhatsAppMessages
    BR->>EVO: POST /message/sendText/arteris (@lid)
    EVO->>WA: Entrega outbound
    WA->>U: Resposta no celular
```

### Diagrama ASCII (produção MVP)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  Render                                                                     │
│  arteris-api (FastAPI + ML)     https://arteris-api.onrender.com            │
└───────────────────────────────────▲─────────────────────────────────────────┘
                                    │ POST /api/chat
┌───────────────────────────────────┴─────────────────────────────────────────┐
│  Railway (projeto: virtuous-fascination)                                    │
│                                                                             │
│  ┌─────────────────┐   webhook    ┌──────────────────────────────────────┐  │
│  │ evolution-api   │─────────────►│ whatsapp-bridge (serviço "ARTERIS")  │  │
│  │ Docker 2.4.0-rc2│◄─────────────│ agente_arteris/whatsapp/backend      │  │
│  │ :8080 interno   │  sendText    │ https://arteris-production.up.railway│  │
│  └────────┬────────┘              └──────────────────────────────────────┘  │
│           │                                                                 │
│  ┌────────▼────────┐                                                        │
│  │ PostgreSQL      │  DATABASE_CONNECTION_URI via referência               │
│  └─────────────────┘                                                        │
│                                                                             │
│  Volumes: /evolution/instances (sessão Baileys) + /app/data (SQLite bridge) │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Papel de cada componente

| Componente | Função |
|------------|--------|
| **Evolution API** | Mantém sessão WhatsApp (Baileys), recebe mensagens, envia texto, dispara webhooks |
| **whatsapp-bridge** | Recebe webhook, persiste conversa (SQLite), chama arteris-api, envia resposta em chunks via Evolution |
| **arteris-api** | Agente IA com dados ML da rodovia; endpoint `POST /api/chat` |
| **PostgreSQL (Railway)** | Metadados Evolution (instâncias, mensagens, contatos) |
| **Volumes Railway** | Persistência da sessão WhatsApp e do banco SQLite do bridge |

---

## 2. Pré-requisitos

### Contas e serviços

| Recurso | Uso |
|---------|-----|
| [GitHub](https://github.com) | Repositório `ARTERIS` conectado ao Render e Railway |
| [Render](https://render.com) | Hospedar `arteris-api` (plano Free) |
| [Railway](https://railway.app) | Postgres + Evolution API + whatsapp-bridge |
| [Groq](https://console.groq.com) | `GROQ_API_KEY` para o agente (tier gratuito) |

### WhatsApp

- Um **número de telefone** dedicado ao bot (ex.: +55 21 99643-8730 conectado à instância `arteris`).
- Um **celular de teste** (idealmente iPhone, para validar LID) com WhatsApp instalado.
- Capacidade de escanear **QR Code** na primeira conexão (Aparelhos conectados → Conectar aparelho).

### Ferramentas locais (opcional, recomendado)

```bash
# Chave Evolution (32 bytes hex)
openssl rand -hex 32

# CLI Railway (deploy e logs)
npm install -g @railway/cli
railway login
railway link   # na raiz do repo ARTERIS
```

---

## 3. Stack e URLs de produção

URLs validadas na sessão de 03/07/2026:

| Componente | Plataforma | Path no repo | URL produção |
|------------|------------|--------------|--------------|
| **arteris-api** | Render | `agente_arteris/Dockerfile.api` (contexto raiz `ARTERIS/`) | `https://arteris-api.onrender.com` |
| **whatsapp-bridge** | Railway | `agente_arteris/whatsapp/backend` | `https://arteris-production.up.railway.app` |
| **evolution-api** | Railway | Imagem Docker (não GitHub) | `https://evolution-api-production-71d9.up.railway.app` |
| **evolution (interno)** | Railway rede privada | — | `http://evolution-api.railway.internal:8080` |
| **Postgres** | Railway plugin | — | `postgres.railway.internal:5432` (via `${{Postgres.DATABASE_URL}}`) |
| **Instância WA** | Evolution | — | `arteris` |
| **arteris-web** | Vercel (opcional) | `agente_arteris/web` | `https://arteris-web.vercel.app` |
| **whatsapp-panel** | Netlify/Vercel (opcional) | `agente_arteris/whatsapp/frontend` | conforme deploy |

### Ordem obrigatória de deploy

1. **Render** — `arteris-api` (demais serviços dependem da URL pública)
2. **Railway** — Postgres → Evolution API → whatsapp-bridge
3. **Webhook + QR** — conectar WhatsApp e apontar Evolution → bridge
4. **Teste E2E** — mensagem curta e pergunta longa

---

## 4. Passo a passo: Evolution API no Railway

### 4.1 Criar projeto e Postgres

1. Railway → **New Project** → **Empty Project** (não use templates genéricos Redis/Postgres em lote).
2. **Add PostgreSQL** → aguarde status **Online**.
3. Anote que o host interno termina em `.railway.internal`.

### 4.2 Serviço evolution-api

1. **New Service** → **Deploy from Docker Image**.
2. **Importante — tags Docker:**
   - Versão inicial estável: `evoapicloud/evolution-api:v2.3.7` (**com** prefixo `v`)
   - Versão com suporte LID melhorado (usada na sessão final): `evoapicloud/evolution-api:2.4.0-rc2` (**sem** prefixo `v`)
   - ❌ `evoapicloud/evolution-api:v2.4.0-rc2` → **não existe** no Docker Hub ("image could not be found")
3. **Settings → Source:** confirme que é **Docker Image**, não repositório GitHub. Se apontar para o repo ARTERIS, o log mostra `./Docker/scripts/deploy_database.sh: No such file or directory` e retorna **502**.
4. **Networking:** gere **domínio público** **antes** de definir `SERVER_URL`.
5. **Volume (crítico):**
   - Monte em `/evolution/instances` (sessão Baileys).
   - Opcionalmente segundo volume em `/evolution/store` (como no `docker-compose.yml` local).
   - ❌ **Não monte `/evolution` inteiro** — isso sobrescreve os arquivos da aplicação dentro do container e causa **502**.
6. Desative **Serverless** / mantenha **1 réplica** mínima (processo contínuo).

### 4.3 Variáveis Evolution — bloco base

Use **Variables → Raw Editor**. Referência Postgres via **Add Reference** → `Postgres` → `DATABASE_URL`.

```env
PORT=8080
SERVER_TYPE=http
SERVER_PORT=8080
SERVER_URL=https://${{RAILWAY_PUBLIC_DOMAIN}}
AUTHENTICATION_API_KEY=SUA_CHAVE_HEX_32_CHARS
DATABASE_ENABLED=true
DATABASE_PROVIDER=postgresql
DATABASE_CONNECTION_URI=${{Postgres.DATABASE_URL}}
DATABASE_CONNECTION_CLIENT_NAME=evolution_arteris
DATABASE_SAVE_DATA_INSTANCE=true
DATABASE_SAVE_DATA_NEW_MESSAGE=true
DATABASE_SAVE_MESSAGE_UPDATE=true
DATABASE_SAVE_DATA_CONTACTS=true
DATABASE_SAVE_DATA_CHATS=true
CACHE_REDIS_ENABLED=false
CACHE_LOCAL_ENABLED=true
LANGUAGE=pt-BR
CONFIG_SESSION_PHONE_CLIENT=Arteris SSH
QRCODE_LIMIT=30
WEBHOOK_GLOBAL_ENABLED=false
```

Gere a chave: `openssl rand -hex 32`. **Nunca** deixe o placeholder `<gere: openssl rand -hex 32>` — isso quebra autenticação.

### 4.4 Variáveis Evolution — fixes finais (estado funcional)

Após upgrade para **2.4.0-rc2** e correção de entrega iOS/LID, estas variáveis são **obrigatórias**:

```env
CONFIG_SESSION_PHONE_VERSION=2.3000.1039700148
WPP_LID_MODE=true
DATABASE_SAVE_IS_ON_WHATSAPP=false
```

| Variável | Valor final | Motivo |
|----------|-------------|--------|
| `CONFIG_SESSION_PHONE_VERSION` | `2.3000.1039700148` | Versão WhatsApp Web compatível; reduz erros de conexão/QR (incl. stream 515) |
| `WPP_LID_MODE` | `true` | Habilita modo LID nativo na Evolution 2.4 |
| `DATABASE_SAVE_IS_ON_WHATSAPP` | `false` | **Desliga cache OnWhatsapp** que redireciona `@lid` → `@s.whatsapp.net` silenciosamente |

> **Nota:** durante troubleshooting inicial usou-se `WPP_LID_MODE=false`. O estado **funcionando** exige `WPP_LID_MODE=true` **combinado** com `DATABASE_SAVE_IS_ON_WHATSAPP=false` e lógica LID no bridge.

### 4.5 Licença Evolution 2.4 (gratuita)

A partir da **2.4.0**, a Evolution exige ativação:

1. Abra `https://SEU-DOMINIO.up.railway.app/manager/login`
2. **Server URL:** URL pública da Evolution
3. **API Key Global:** valor de `AUTHENTICATION_API_KEY`
4. Registre e-mail (preferir Gmail/Outlook — e-mails institucionais podem bloquear o magic link)
5. Clique no link recebido (expira em ~15 min)
6. Valide:

```bash
curl -s https://evolution-api-production-71d9.up.railway.app/license/status
# Esperado: license "active"
```

### 4.6 Erros comuns na subida

| Log / HTTP | Causa | Correção |
|------------|-------|----------|
| **502** + `deploy_database.sh: No such file` | Source = GitHub ou volume em `/evolution` | Docker Image + volume só em `/evolution/instances` |
| **404** (melhora vs 502) | App sobe, mas DB falha | Corrigir `DATABASE_CONNECTION_URI` |
| **P1000** Prisma auth failed | URI colada manualmente com credenciais erradas | Usar referência `${{Postgres.DATABASE_URL}}` |
| **200** na raiz | Evolution online | Prosseguir para instância + QR |

---

## 5. Passo a passo: whatsapp-bridge (ARTERIS) no Railway

### 5.1 Configuração do serviço

1. **New Service** → GitHub → repositório `ARTERIS`.
2. **Root Directory:** `agente_arteris/whatsapp/backend` (obrigatório — build na raiz falha com `Cannot find module` / `better-sqlite3`).
3. **Builder:** Dockerfile (ver `railway.toml`).
4. **Volume:** 0,5 GB → mount `/app/data` (SQLite + QR codes).
5. Gere **domínio público** do bridge.

### 5.2 Variáveis do bridge

```env
NODE_ENV=production
PORT=3001
EVOLUTION_API_URL=http://evolution-api.railway.internal:8080
EVOLUTION_API_KEY=MESMA_CHAVE_DA_EVOLUTION
INSTANCE_NAME=arteris
ARTERIS_API_URL=https://arteris-api.onrender.com
HISTORY_WINDOW=10
DB_PATH=/app/data/whatsapp.sqlite
```

### 5.3 Regra crítica: chaves devem coincidir

```
EVOLUTION_API_KEY (bridge)  ===  AUTHENTICATION_API_KEY (evolution-api)
```

Se divergirem, o bridge recebe mensagens via webhook mas falha ao enviar com **401 Unauthorized**. Nos logs:

```
Falha ao enviar texto pela Evolution: { status: 401, error: 'Unauthorized' }
```

Após alterar a chave, faça **redeploy nos dois serviços**.

### 5.4 Deploy do bridge a partir do código local

```bash
cd agente_arteris/whatsapp/backend
npx railway up -s ARTERIS -d -y
```

O Railway faz deploy dos arquivos locais sem exigir commit.

### 5.5 Health check

```bash
curl -s https://arteris-production.up.railway.app/api/health
# {"ok":true,"service":"arteris-whatsapp-bridge"}

curl -s https://arteris-production.up.railway.app/api/dashboard/status
# Confirma arteris.ok e whatsapp.ok
```

---

## 6. Configuração do webhook

### 6.1 URL correta

```
https://arteris-production.up.railway.app/api/webhook/evolution
```

**Sem espaço** no início ou fim. Erro real encontrado na sessão:

```
' https://arteris-production.up.railway.app/api/webhook/evolution'
 ↑ espaço — webhook falha silenciosamente, bridge não recebe nada
```

### 6.2 Eventos

Somente **`MESSAGES_UPSERT`**. O bridge ignora outros eventos em `parseWebhook()`.

### 6.3 Configurar via API

```bash
export EVOLUTION_API_URL="https://evolution-api-production-71d9.up.railway.app"
export EVOLUTION_API_KEY="sua-chave-hex-32"
export INSTANCE_NAME="arteris"
export WEBHOOK_URL="https://arteris-production.up.railway.app/api/webhook/evolution"

curl -s -X POST "${EVOLUTION_API_URL}/webhook/set/${INSTANCE_NAME}" \
  -H "apikey: ${EVOLUTION_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "{\"webhook\":{\"url\":\"${WEBHOOK_URL}\",\"enabled\":true,\"events\":[\"MESSAGES_UPSERT\"]}}"
```

### 6.4 Verificar webhook configurado

No Evolution Manager → instância `arteris` → Webhook, ou consulte logs após mensagem de teste: deve aparecer POST para a URL **sem espaço**.

---

## 7. QR Code, reconexão e erro 515

### 7.1 Primeira conexão

**Opção A — Evolution Manager (recomendado em produção):**

1. Acesse `https://SEU-DOMINIO.up.railway.app/manager`
2. Login com Server URL + API Key Global
3. Crie instância:
   - **Instance Name:** `arteris`
   - **Integration:** `WHATSAPP-BAILEYS`
   - **QR Code:** ativado
4. Escaneie QR no WhatsApp → Aparelhos conectados → Conectar aparelho

**Opção B — Script local:**

```bash
cd agente_arteris/whatsapp
cp .env.production.example .env   # preencher URLs — NÃO commitar

export EVOLUTION_API_URL="https://evolution-api-production-71d9.up.railway.app"
export EVOLUTION_API_KEY="sua-chave"
export INSTANCE_NAME="arteris"

./scripts/connect-whatsapp.sh
```

**Opção C — API direta:**

```bash
curl -s "${EVOLUTION_API_URL}/instance/connect/arteris" \
  -H "apikey: ${EVOLUTION_API_KEY}"
```

### 7.2 Erro stream 515 (reconexão)

Sintoma nos logs Evolution:

```
stream:error 515
Instance is being deleted/ended, skipping reconnection
```

Sequência típica: QR gerado → erro 515 (WhatsApp troca sessão) → instância fica `close` → reconexão automática trava.

**Procedimento de recuperação:**

1. No celular do bot: WhatsApp → **Aparelhos conectados** → remova sessões antigas (Arteris/Evolution).
2. Aguarde **2–3 minutos** (Evolution terminar delete/end).
3. Atualize `CONFIG_SESSION_PHONE_VERSION` se necessário.
4. No Manager: **logout** da instância `arteris` ou delete + recrie.
5. Escaneie **novo QR**.
6. Reconfigure webhook (se URL foi perdida no recreate).

### 7.3 Quando re-scan é necessário

- Volume apagado ou remontado incorretamente
- Serviço hibernou por muito tempo (Railway Free)
- Ban ou troca de número
- Erro 515 com instância presa em estado `close`

Com volumes corretos e processo contínuo, re-scan **não** deve ser frequente.

---

## 8. Problema LID iOS — sintomas, causa e soluções

### 8.1 Sintomas

- Mensagem **entrante** funciona (usuário manda "oi", bot recebe).
- Resposta aparece no **Evolution Manager Chat**.
- Resposta **não chega no iPhone** do usuário.
- Logs Evolution mostram envio para `5521997923007@s.whatsapp.net` mesmo quando o bridge pediu `96293602988144@lid`.
- Mensagens curtas podem funcionar intermitentemente; longas quase sempre falham.
- Status outbound: stub **463**, `msgStatus: 0` ou aparente sucesso (201) sem entrega real.

### 8.2 Contexto técnico: o que é LID

WhatsApp no iOS usa identificadores **LID** (`96293602988144@lid`) em paralelo ao número tradicional (`5521997923007@s.whatsapp.net`). No webhook:

```json
{
  "remoteJid": "5521997923007@s.whatsapp.net",
  "remoteJidAlt": "96293602988144@lid",
  "addressingMode": "lid",
  "source": "ios"
}
```

### 8.3 Causa raiz (confirmada nos logs)

1. Bridge envia corretamente para `@lid`.
2. Evolution consulta **cache OnWhatsapp** (`DATABASE_SAVE_IS_ON_WHATSAPP` ativo por padrão).
3. Cache resolve LID → PN e envia para `@s.whatsapp.net`.
4. Manager mostra a mensagem; **WhatsApp no iOS não entrega** porque a rota correta é `@lid`.

### 8.4 Soluções aplicadas (camadas)

| Camada | Ação |
|--------|------|
| **Evolution env** | `DATABASE_SAVE_IS_ON_WHATSAPP=false`, `WPP_LID_MODE=true` |
| **Evolution versão** | Upgrade `v2.3.7` → `2.4.0-rc2` + licença ativa |
| **Bridge código** | `resolveSendTargets()` prioriza `@lid` em iOS; nunca fallback silencioso para PN |
| **Bridge envio** | Sem `quoted` reply em contatos LID (quoted+PN falha no celular) |
| **Bridge chunking** | Respostas longas em partes de ~1200 chars com pausa 1500 ms |

---

## 9. Código do bridge: LID, chunks e envio

Arquivos principais:

- `agente_arteris/whatsapp/backend/src/services/evolutionService.js`
- `agente_arteris/whatsapp/backend/src/controllers/webhookController.js`
- `agente_arteris/whatsapp/backend/src/services/arterisService.js`
- `agente_arteris/whatsapp/backend/src/utils/whatsappFormat.js`

### 9.1 `resolveSendTargets(ctx)`

Monta candidatos de envio a partir do contexto do webhook:

```javascript
// iOS/LID: só @lid, sem fallback para @s.whatsapp.net
if (needsLidDelivery(ctx)) {
  add(lidJid, 'lid');
  if (!lidJid) add(pnJid, 'pn');  // só se LID ausente
  return targets;
}
// Demais contatos: PN primeiro, LID como fallback
add(pnJid, 'pn');
add(lidJid, 'lid');
```

`needsLidDelivery()` retorna `true` quando:

- `source === 'ios'`
- `addressingMode === 'lid'`
- `remoteJid` ou `remoteJidAlt` termina em `@lid`

### 9.2 `sendTextChunks(ctx, chunks)`

```javascript
const delayMs = parseInt(process.env.WHATSAPP_CHUNK_DELAY_MS || '1500', 10);
// Para cada parte:
// - skipQuoted = true se LID ou se não é a 1ª parte
// - sleep(delayMs) entre partes
```

Variáveis opcionais:

| Variável | Default | Função |
|----------|---------|--------|
| `WHATSAPP_CHUNK_MAX_LEN` | `1200` | Tamanho máximo por parte |
| `WHATSAPP_CHUNK_DELAY_MS` | `1500` | Pausa entre partes (ms) |

### 9.3 Chunking em `arterisService.js`

```javascript
const text = formatForWhatsApp(raw);
const chunks = splitWhatsAppMessages(text);  // default 1200 chars
```

`splitWhatsAppMessages()` respeita parágrafos (`\n\n`) antes de cortar bruscamente.

### 9.4 Fluxo no `webhookController.js`

1. `parseWebhook(req.body)` — extrai telefone, LID, texto, `messageId`, `source`.
2. Deduplica por `messageId`.
3. `arterisService.generateReply()` → API Render.
4. `evolutionService.sendTextChunks(parsed, result.chunks)` — envia com contexto LID completo.

### 9.5 Regras de ouro no envio

- **Nunca** enviar para `@s.whatsapp.net` quando `needsLidDelivery()` for true (exceto se `@lid` estiver ausente).
- **Nunca** usar `quoted` reply em threads LID — aparece no Manager, não no celular.
- Log esperado no bridge: `Evolution sendText → 96293602988144@lid (lid, N chars) [sem quoted]`.

---

## 10. API Render — arteris-api

### 10.1 Deploy

1. Render → **New → Blueprint** (ou Web Service manual).
2. Blueprint: `agente_arteris/render.yaml`.
3. **Docker context:** raiz do repo `ARTERIS/`.
4. **Dockerfile:** `agente_arteris/Dockerfile.api`.
5. Plano **Free**, health check `/docs`.
6. Preencher `GROQ_API_KEY` quando solicitado (**obrigatório** para o agente responder).

### 10.2 Variáveis

| Variável | Obrigatória | Exemplo |
|----------|-------------|---------|
| `GROQ_API_KEY` | **Sim** | `gsk_...` |
| `GROQ_MODEL` | Não | `llama-3.3-70b-versatile` |
| `PORT` | Sim (render.yaml) | `8001` |
| `XAI_API_KEY` | Não | deixar vazio |
| `OLLAMA_BASE_URL` | Não | deixar vazio (localhost não funciona no Render) |

### 10.3 Testes

```bash
# Swagger
curl -s https://arteris-api.onrender.com/docs | head

# Health
curl -s https://arteris-api.onrender.com/health

# Chat direto
curl -s -X POST https://arteris-api.onrender.com/api/chat \
  -H "Content-Type: application/json" \
  -d '{"pergunta":"Quais os 5 trechos mais críticos?"}'
```

> **Cold start:** Render Free dorme após ~15 min sem tráfego. Primeira requisição pode levar **30–90 s** (carrega modelos ML). Aqueça com `curl /docs` antes de testar WhatsApp.

---

## 11. Roteiro de teste end-to-end

### Teste 1 — Infraestrutura

```bash
# API Render
curl -s -o /dev/null -w "%{http_code}" https://arteris-api.onrender.com/docs
# Esperado: 200

# Evolution
curl -s -o /dev/null -w "%{http_code}" https://evolution-api-production-71d9.up.railway.app
# Esperado: 200

# Bridge
curl -s https://arteris-production.up.railway.app/api/health
# {"ok":true,...}

# Status integrado
curl -s https://arteris-production.up.railway.app/api/dashboard/status
# arteris.ok: true, whatsapp.ok: true (state: open)
```

### Teste 2 — Mensagem curta ("oi")

1. Do celular de teste (+55 21 997923007), envie **"oi"** para o número conectado (+55 21 99643-8730).
2. Aguarde até 60 s (cold start Render).
3. **Esperado:** resposta de boas-vindas no WhatsApp do celular.
4. Logs bridge: `Mensagem recebida`, `Evolution sendText → ...@lid (lid)`, `Resposta enviada`.

### Teste 3 — Pergunta longa

1. Envie: **"Quais são os 5 trechos mais críticos?"**
2. **Esperado:** resposta em **múltiplas partes** (~1200 chars cada), com pausa entre elas.
3. Logs bridge: `Resposta gerada: N chars → M parte(s) (via groq)`.
4. Todas as partes devem chegar no celular (não só no Manager).

### Teste 4 — Manager vs celular

1. Evolution Manager → Chat → envie "teste" para o contato.
2. Se aparecer no Manager **mas não no celular**, o problema LID ainda não está resolvido — revisar seção 8.

### Checklist final

| # | Verificação | OK? |
|---|-------------|-----|
| 1 | Licença Evolution `active` | |
| 2 | Instância `arteris` state `open` | |
| 3 | Webhook URL sem espaço, evento `MESSAGES_UPSERT` | |
| 4 | `EVOLUTION_API_KEY` === `AUTHENTICATION_API_KEY` | |
| 5 | `DATABASE_SAVE_IS_ON_WHATSAPP=false` | |
| 6 | `WPP_LID_MODE=true` | |
| 7 | Bridge deployado com `sendTextChunks` | |
| 8 | "oi" chega no celular | |
| 9 | Pergunta longa chega em partes no celular | |

---

## 12. Tabela de troubleshooting

| Sintoma | Causa provável | Solução |
|---------|----------------|---------|
| Evolution **502** | Source GitHub ou volume em `/evolution` | Docker Image + volume `/evolution/instances` |
| Evolution **404** + P1000 | Credenciais Postgres erradas | `DATABASE_CONNECTION_URI=${{Postgres.DATABASE_URL}}` |
| QR não aparece | `SERVER_URL` ausente ou sem `https://` | Gerar domínio público, definir `SERVER_URL` |
| Manager pede API Key | Chave placeholder ou URL incompleta | Chave real + URL completa `...railway.app` |
| Webhook não dispara | URL com **espaço** no início | Reconfigurar webhook via API, URL trimada |
| Bridge recebe, não responde | `EVOLUTION_API_KEY` ≠ `AUTHENTICATION_API_KEY` | Igualar chaves, redeploy ambos |
| Envio **401** | Mesmo caso acima | Idem |
| Resposta no Manager, não no celular | Cache OnWhatsapp redireciona LID→PN | `DATABASE_SAVE_IS_ON_WHATSAPP=false`, `WPP_LID_MODE=true`, código bridge LID |
| "oi" funciona, longa não | Chunks grandes ou envio via PN | Chunks 1200, delay 1500 ms, `@lid` only |
| Imagem Docker not found | Tag errada `v2.4.0-rc2` | Usar `2.4.0-rc2` **sem** `v` |
| Licença inactive | E-mail não confirmado | Reenviar com e-mail pessoal, link em 15 min |
| Instância `close` + erro **515** | Sessão presa em delete/end | Remover aparelhos no celular, aguardar, novo QR |
| API lenta / timeout | Render cold start | `curl /docs` para aquecer; aguardar 30–90 s |
| Bridge build fail | Root Directory errado | `agente_arteris/whatsapp/backend` + Dockerfile |
| `better-sqlite3` fail | Nixpacks em vez de Docker | Forçar builder Dockerfile |
| Mensagem duplicada | Webhook retentativa | Bridge deduplica por `messageId` (comportamento normal) |

---

## 13. Comandos úteis

### curl — diagnóstico rápido

```bash
# Estado da instância WhatsApp
curl -s -H "apikey: SUA_CHAVE" \
  "https://evolution-api-production-71d9.up.railway.app/instance/connectionState/arteris"

# Licença Evolution 2.4
curl -s "https://evolution-api-production-71d9.up.railway.app/license/status"

# Enviar teste manual via LID
curl -s -X POST \
  "https://evolution-api-production-71d9.up.railway.app/message/sendText/arteris" \
  -H "apikey: SUA_CHAVE" \
  -H "Content-Type: application/json" \
  -d '{"number":"96293602988144@lid","text":"oi","linkPreview":false,"delay":800}'

# Health bridge
curl -s https://arteris-production.up.railway.app/api/health

# Status completo
curl -s https://arteris-production.up.railway.app/api/dashboard/status | python3 -m json.tool

# Aquecer API Render
curl -s -o /dev/null -w "HTTP %{http_code}\n" https://arteris-api.onrender.com/docs
```

### Railway CLI — logs e deploy

```bash
cd /Users/hnogueira/ARTERIS
railway link                    # projeto virtuous-fascination

# Logs Evolution (últimas linhas)
npx railway logs -s evolution-api --lines 150

# Logs bridge
npx railway logs -s ARTERIS --lines 100

# Filtrar envios LID
npx railway logs -s evolution-api --lines 400 2>&1 | rg -i "send|@lid|515|463|OnWhatsapp"

# Variáveis Evolution
npx railway variables -s evolution-api

# Deploy bridge local
cd agente_arteris/whatsapp/backend
npx railway up -s ARTERIS -d -y

# Redeploy Evolution (após mudar env)
npx railway redeploy -s evolution-api
```

### Gerar chave Evolution

```bash
openssl rand -hex 32
```

---

## 14. Referências no repositório

| Arquivo | Função |
|---------|--------|
| `agente_arteris/DEPLOY.md` | Guia geral MVP (Vercel + Render + Railway) |
| `agente_arteris/whatsapp/RAILWAY_PASTE.md` | Blocos de variáveis prontos para colar |
| `agente_arteris/whatsapp/docker-compose.yml` | Stack local / VPS completa |
| `agente_arteris/whatsapp/backend/railway.toml` | Config Railway do bridge |
| `agente_arteris/render.yaml` | Blueprint Render da API |
| `agente_arteris/whatsapp/scripts/connect-whatsapp.sh` | QR code via CLI |
| `agente_arteris/whatsapp/.env.production.example` | Template de URLs (não commitar secrets) |

---

## 15. Limitações do tier gratuito

| Expectativa | Realidade |
|-------------|-----------|
| Sessão WA sempre ativa | Railway/Render Free podem hibernar → risco de desconexão |
| Sem re-scan QR | Possível **se** volumes persistirem e serviço não dormir |
| Resposta instantânea | Cold start Render 30–90 s na 1ª mensagem após idle |
| 100% grátis para produção | MVP/demo OK; SLA exige plano pago ou VPS |

**Alternativa híbrida:** Evolution + bridge + Postgres num VPS (~R$ 25/mês) com `docker-compose.yml` local; manter Render + Vercel grátis para API e web.

---

## 16. Resumo das correções que levaram ao estado funcional

1. **Evolution Source = Docker Image** (não GitHub).
2. **Volume em `/evolution/instances`** (não `/evolution` inteiro).
3. **`DATABASE_CONNECTION_URI`** via referência Railway (não URI manual).
4. **`AUTHENTICATION_API_KEY` real** + mesma chave no bridge.
5. **`SERVER_URL`** com domínio público HTTPS.
6. **Upgrade** `v2.3.7` → `2.4.0-rc2` (sem prefixo `v`) + **licença ativa**.
7. **Webhook URL sem espaço**, evento **`MESSAGES_UPSERT`** only.
8. **`DATABASE_SAVE_IS_ON_WHATSAPP=false`** + **`WPP_LID_MODE=true`**.
9. **Bridge:** `resolveSendTargets` LID-first, `sendTextChunks` 1200/1500ms, sem quoted em LID.
10. **Teste E2E:** "oi" curto + pergunta longa entregues no iPhone via `@lid`.

---

*Documento gerado a partir da sessão de deploy de 03/07/2026. Para atualizações de variáveis prontas para colar, consulte também `agente_arteris/whatsapp/RAILWAY_PASTE.md`.*
