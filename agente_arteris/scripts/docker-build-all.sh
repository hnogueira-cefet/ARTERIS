#!/usr/bin/env bash
# Valida build das 4 imagens Docker do MVP (local/CI). Não faz deploy.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if ! docker info >/dev/null 2>&1; then
  echo "❌ Docker daemon indisponível. Inicie o Docker Desktop e rode novamente."
  exit 1
fi

echo "==> 1/4 arteris-api (contexto: raiz ARTERIS/)"
docker build -f agente_arteris/Dockerfile.api -t arteris-api:mvp .

echo "==> 2/4 arteris-web"
docker build -f agente_arteris/Dockerfile.web -t arteris-web:mvp .

echo "==> 3/4 whatsapp-bridge"
docker build -f agente_arteris/whatsapp/backend/Dockerfile \
  -t arteris-whatsapp-bridge:mvp agente_arteris/whatsapp/backend

echo "==> 4/4 whatsapp-panel"
docker build -f agente_arteris/whatsapp/frontend/Dockerfile \
  --build-arg VITE_API_URL=http://localhost:3001 \
  -t arteris-whatsapp-panel:mvp agente_arteris/whatsapp/frontend

echo ""
echo "✅ 4 imagens OK: arteris-api:mvp arteris-web:mvp arteris-whatsapp-bridge:mvp arteris-whatsapp-panel:mvp"
