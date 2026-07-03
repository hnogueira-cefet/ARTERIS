#!/usr/bin/env bash
# Inicia backend (8001) + frontend (3000) — Arteris SSH Platform
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if [ -f agente_arteris/.env ]; then
  set -a && source agente_arteris/.env && set +a
fi

source .venv/bin/activate
pip install -q python-dotenv httpx 2>/dev/null || true

# Libera portas se ocupadas por instâncias antigas
lsof -ti:8001 | xargs kill -9 2>/dev/null || true
lsof -ti:3000 | xargs kill -9 2>/dev/null || true
sleep 1

echo "▶ Backend :8001 (aguarde ~30s na 1ª execução — carrega ML)"
uvicorn agente_arteris.backend.main:app --host 127.0.0.1 --port 8001 &
BACK_PID=$!

echo "▶ Frontend :3000"
cd agente_arteris/web
[ -d node_modules ] || npm install
unset PORT
npm run dev &
WEB_PID=$!

echo ""
echo "✅ http://localhost:3000/apresentacao"
echo "   Backend: http://localhost:8001/docs"
echo ""
wait $BACK_PID $WEB_PID
