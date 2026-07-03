#!/usr/bin/env bash
# Sobe plataforma Arteris + WhatsApp (Evolution API) e gera QR Code para pareamento.
#
# Uso:
#   ./agente_arteris/scripts/start-all.sh              # stack completa (Docker WhatsApp)
#   ./agente_arteris/scripts/start-all.sh --local      # bridge/painel locais (Evolution no Docker)
#   ./agente_arteris/scripts/start-all.sh --no-qr      # não gera QR (já conectado)
#   ./agente_arteris/scripts/start-all.sh --build      # reconstrói imagens Docker
#   ./agente_arteris/scripts/start-all.sh --app-only     # só Arteris (WhatsApp já rodando)
#
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
AGENTE="$ROOT/agente_arteris"
WHATSAPP="$AGENTE/whatsapp"
MODE="docker"
SKIP_QR=false
DOCKER_BUILD=false
APP_ONLY=false

for arg in "$@"; do
  case "$arg" in
    --local) MODE="local" ;;
    --no-docker) MODE="nodocker" ;;
    --no-qr) SKIP_QR=true ;;
    --build) DOCKER_BUILD=true ;;
    --app-only) APP_ONLY=true ;;
    -h|--help)
      sed -n '2,8p' "$0" | sed 's/^# \?//'
      exit 0
      ;;
    *)
      echo "Opção desconhecida: $arg (use --help)"
      exit 1
      ;;
  esac
done

PIDS=()

cleanup() {
  echo ""
  echo "Encerrando processos em background..."
  for pid in "${PIDS[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT INT TERM

wait_for_url() {
  local url="$1"
  local label="$2"
  local max="${3:-90}"
  echo -n "   Aguardando $label"
  for _ in $(seq 1 "$max"); do
    if curl -sf "$url" >/dev/null 2>&1; then
      echo " ✓"
      return 0
    fi
    echo -n "."
    sleep 2
  done
  echo " ✗"
  echo "   Timeout: $url não respondeu."
  return 1
}

free_port() {
  local port="$1"
  lsof -ti:"$port" | xargs kill -9 2>/dev/null || true
}

echo "══════════════════════════════════════════════════════════"
echo "  Arteris SSH — subida completa (app + WhatsApp + QR)"
echo "══════════════════════════════════════════════════════════"
echo ""

# ── Ambiente Python (Arteris) ───────────────────────────────────────────────
if [ ! -d "$ROOT/.venv" ]; then
  echo "❌ Virtualenv não encontrado em $ROOT/.venv"
  echo "   Execute: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

if [ -f "$AGENTE/.env" ]; then
  set -a && source "$AGENTE/.env" && set +a
fi

# Garante .env do WhatsApp (variáveis carregadas só na etapa WhatsApp — evita PORT=3001 no Next.js)
if [ ! -f "$WHATSAPP/.env" ]; then
  if [ -f "$WHATSAPP/.env.example" ]; then
    cp "$WHATSAPP/.env.example" "$WHATSAPP/.env"
    echo "⚠️  Criado $WHATSAPP/.env a partir do exemplo — configure EVOLUTION_API_KEY."
  else
    echo "❌ Arquivo $WHATSAPP/.env não encontrado."
    exit 1
  fi
fi

load_whatsapp_env() {
  set -a
  # shellcheck disable=SC1091
  source "$WHATSAPP/.env"
  set +a
  INSTANCE_NAME="${INSTANCE_NAME:-${EVOLUTION_INSTANCE_NAME:-arteris}}"
  EVOLUTION_API_URL="${EVOLUTION_API_URL:-http://localhost:8080}"
}

# ── Libera portas ─────────────────────────────────────────────────────────────
echo "▶ Liberando portas..."
free_port 8001
free_port 3000
free_port 3001
free_port 5174
sleep 1

# ── 1. Backend Arteris (8001) ─────────────────────────────────────────────────
echo ""
echo "▶ [1/4] Backend Arteris (:8001)"
source "$ROOT/.venv/bin/activate"
pip install -q python-dotenv httpx 2>/dev/null || true
(
  cd "$ROOT"
  uvicorn agente_arteris.backend.main:app --host 127.0.0.1 --port 8001
) &
PIDS+=($!)
wait_for_url "http://127.0.0.1:8001/docs" "FastAPI" 120 || true

# ── 2. Frontend Arteris (3000) ────────────────────────────────────────────────
echo ""
echo "▶ [2/4] Frontend Arteris (:3000)"
(
  cd "$AGENTE/web"
  [ -d node_modules ] || npm install --silent
  unset PORT
  npm run dev
) &
PIDS+=($!)
wait_for_url "http://127.0.0.1:3000/apresentacao" "Frontend Next.js" 60 || true

if [ "$APP_ONLY" = true ]; then
  echo ""
  echo "══════════════════════════════════════════════════════════"
  echo "  ✅ Arteris em execução (WhatsApp não alterado)"
  echo "══════════════════════════════════════════════════════════"
  echo ""
  echo "  Plataforma Arteris : http://localhost:3000/apresentacao"
  echo "  API Arteris        : http://localhost:8001/docs"
  echo ""
  wait
fi

# ── 3. WhatsApp ───────────────────────────────────────────────────────────────
echo ""
echo "▶ [3/4] Stack WhatsApp (modo: $MODE)"

load_whatsapp_env

if [ "${EVOLUTION_API_KEY:-}" = "coloque-sua-api-key-aqui" ] || [ -z "${EVOLUTION_API_KEY:-}" ]; then
  echo "⚠️  Defina EVOLUTION_API_KEY em $WHATSAPP/.env antes de conectar o WhatsApp."
fi

WEBHOOK_URL="http://localhost:3001/api/webhook/evolution"

case "$MODE" in
  docker)
    if ! command -v docker >/dev/null 2>&1; then
      echo "❌ Docker não encontrado. Use --local ou --no-docker."
      exit 1
    fi
    (
      cd "$WHATSAPP"
    if [ "$DOCKER_BUILD" = true ]; then
      docker compose up -d --build || echo "⚠️  Docker WhatsApp falhou — Arteris continua rodando."
    else
      docker compose up -d || echo "⚠️  Docker WhatsApp falhou — Arteris continua rodando."
    fi
    )
    WEBHOOK_URL="http://whatsapp-bridge:3001/api/webhook/evolution"
    wait_for_url "${EVOLUTION_API_URL%/}" "Evolution API" 90
    wait_for_url "http://127.0.0.1:3001/api/health" "Bridge WhatsApp" 60 || true
    ;;

  local)
    if ! command -v docker >/dev/null 2>&1; then
      echo "❌ Docker necessário para Evolution API no modo --local."
      exit 1
    fi
    (
      cd "$WHATSAPP"
      docker compose up -d evolution-postgres evolution-api
    )
    wait_for_url "${EVOLUTION_API_URL%/}" "Evolution API" 90

    (
      cd "$WHATSAPP/backend"
      [ -d node_modules ] || npm install --silent
      npm run dev
    ) &
    PIDS+=($!)

    (
      cd "$WHATSAPP/frontend"
      [ -d node_modules ] || npm install --silent
      npm run dev
    ) &
    PIDS+=($!)

    WEBHOOK_URL="http://host.docker.internal:3001/api/webhook/evolution"
    wait_for_url "http://127.0.0.1:3001/api/health" "Bridge WhatsApp" 60 || true
    ;;

  nodocker)
    (
      cd "$WHATSAPP/backend"
      [ -d node_modules ] || npm install --silent
      npm run dev
    ) &
    PIDS+=($!)

    (
      cd "$WHATSAPP/frontend"
      [ -d node_modules ] || npm install --silent
      npm run dev
    ) &
    PIDS+=($!)

    wait_for_url "${EVOLUTION_API_URL%/}" "Evolution API" 30 || true
    wait_for_url "http://127.0.0.1:3001/api/health" "Bridge WhatsApp" 60 || true
    ;;
esac

# ── 4. QR Code + webhook ──────────────────────────────────────────────────────
echo ""
echo "▶ [4/4] Conexão WhatsApp (QR Code)"

if [ "$SKIP_QR" = false ]; then
  chmod +x "$WHATSAPP/scripts/connect-whatsapp.sh"
  WEBHOOK_URL="$WEBHOOK_URL" "$WHATSAPP/scripts/connect-whatsapp.sh" || true
else
  echo "   (--no-qr) Pulando geração do QR Code."
fi

# Configura webhook na instância Evolution (bridge recebe mensagens)
BASE="${EVOLUTION_API_URL%/}"
if [ -n "${EVOLUTION_API_KEY:-}" ] && [ "${EVOLUTION_API_KEY}" != "coloque-sua-api-key-aqui" ]; then
  echo ""
  echo "==> Configurando webhook da instância '${INSTANCE_NAME}'..."
  curl -s -X POST "${BASE}/webhook/set/${INSTANCE_NAME}" \
    -H "apikey: ${EVOLUTION_API_KEY}" \
    -H "Content-Type: application/json" \
    -d "{\"webhook\":{\"url\":\"${WEBHOOK_URL}\",\"enabled\":true,\"events\":[\"MESSAGES_UPSERT\"]}}" \
    | head -c 400
  echo ""
fi

# ── Resumo ────────────────────────────────────────────────────────────────────
echo ""
echo "══════════════════════════════════════════════════════════"
echo "  ✅ Stack em execução"
echo "══════════════════════════════════════════════════════════"
echo ""
echo "  Plataforma Arteris : http://localhost:3000/apresentacao"
echo "  API Arteris        : http://localhost:8001/docs"
echo "  Painel WhatsApp    : http://localhost:5174"
echo "  Bridge WhatsApp    : http://localhost:3001/api/dashboard/status"
echo "  Evolution API      : ${EVOLUTION_API_URL}"
echo ""
echo "  QR Code (se gerado): $WHATSAPP/data/qrcode-${INSTANCE_NAME}.png"
echo "  Escaneie no WhatsApp → Aparelhos conectados → Conectar aparelho"
echo ""
echo "  Pressione Ctrl+C para encerrar (modo local/nodocker)."
if [ "$MODE" = "docker" ]; then
  echo "  Containers Docker continuam rodando após Ctrl+C."
  echo "  Para parar: cd agente_arteris/whatsapp && docker compose down"
  trap - EXIT INT TERM
fi
echo ""

wait
