# Railway — colar variáveis (copiar/colar)

Use **Raw Editor** em cada serviço. Substitua referências `${{...}}` pelo seletor **Add Reference** do Railway quando possível.

> **Não consigo acessar sua conta Railway.** Este arquivo corrige os erros mais comuns. Se ainda falhar, copie as últimas 30 linhas do log (**Deployments → View logs**) e envie no chat.

---

## 1. evolution-api (Docker: `evoapicloud/evolution-api:v2.3.7`)

**Settings → Networking:** gere domínio público **antes** de definir `SERVER_URL`.

**Variables → Raw Editor:**

```env
PORT=8080
SERVER_TYPE=http
SERVER_PORT=8080
SERVER_URL=https://${{RAILWAY_PUBLIC_DOMAIN}}
AUTHENTICATION_API_KEY=SUA_CHAVE_HEX_32_CHARS
DATABASE_ENABLED=true
DATABASE_PROVIDER=postgresql
DATABASE_CONNECTION_URI=${{Postgres.DATABASE_URL}}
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
```

**Volume:** mount `/evolution` (já configurado).

**Erros comuns:**
| Log | Correção |
|-----|----------|
| `ECONNREFUSED` / database | `DATABASE_CONNECTION_URI` = referência `${{Postgres.DATABASE_URL}}` |
| QR não carrega | `SERVER_URL` deve ser `https://` + domínio público da Evolution |
| Crash na porta | Adicione `PORT=8080` e `SERVER_PORT=8080` |
| Prisma / migration | Redeploy após Postgres estar **Online** |

Gere a chave localmente: `openssl rand -hex 32`

---

## 2. ARTERIS / whatsapp-bridge (GitHub → Root: `agente_arteris/whatsapp/backend`)

**Settings:**
- Root Directory: `agente_arteris/whatsapp/backend`
- Builder: Dockerfile

**Variables → Raw Editor:**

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

> Use URL **interna** `evolution-api.railway.internal` no bridge (mesmo projeto). Se o nome do serviço for outro, ajuste (ex.: `http://NOME-DO-SERVICO.railway.internal:8080`).

**Settings → Networking:** gere domínio público do bridge.

Teste após deploy:
```bash
curl -s https://SEU-BRIDGE.up.railway.app/api/health
```

**Erros comuns:**
| Log | Correção |
|-----|----------|
| `Cannot find module` / build na raiz | Root Directory **deve** ser `agente_arteris/whatsapp/backend` |
| `better-sqlite3` compile fail | Confirme que usa Dockerfile (não Nixpacks) |
| `ARTERIS_API_URL não configurada` | Variável faltando no bridge |
| 502 no health | Aguarde deploy; confira `PORT=3001` |

---

## 3. Postgres

Não altere manualmente. Use só `DATABASE_URL` via referência na Evolution.

---

## 4. Ordem de deploy

1. Postgres → **Online**
2. evolution-api → **Online** (teste: `curl -s https://SUA-EVOLUTION.up.railway.app` )
3. ARTERIS (bridge) → **Online** (teste health acima)
4. Webhook + QR (ver `DEPLOY.md` seção 5)

---

## 5. Webhook (após tudo Online)

```bash
curl -X POST "https://SUA-EVOLUTION.up.railway.app/webhook/set/arteris" \
  -H "apikey: SUA_CHAVE" \
  -H "Content-Type: application/json" \
  -d '{"webhook":{"url":"https://SEU-BRIDGE.up.railway.app/api/webhook/evolution","enabled":true,"events":["MESSAGES_UPSERT"]}}'
```
