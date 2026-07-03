#!/usr/bin/env bash
# Sobe stack completa no Docker: plataforma Arteris + WhatsApp
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COMPOSE="$ROOT/agente_arteris/docker-compose.yml"
BUILD=false

for arg in "$@"; do
  case "$arg" in
    --build) BUILD=true ;;
    -h|--help)
      echo "Uso: $0 [--build]"
      echo "  --build  reconstrói imagens (1ª vez ou após mudanças no código)"
      exit 0
      ;;
  esac
done

if [ ! -f "$ROOT/agente_arteris/.env" ] && [ -f "$ROOT/agente_arteris/.env.example" ]; then
  cp "$ROOT/agente_arteris/.env.example" "$ROOT/agente_arteris/.env"
  echo "⚠️  Criado agente_arteris/.env — configure GROQ_API_KEY se quiser LLM."
fi

if [ ! -f "$ROOT/agente_arteris/whatsapp/.env" ] && [ -f "$ROOT/agente_arteris/whatsapp/.env.example" ]; then
  cp "$ROOT/agente_arteris/whatsapp/.env.example" "$ROOT/agente_arteris/whatsapp/.env"
  echo "⚠️  Criado whatsapp/.env — configure EVOLUTION_API_KEY."
fi

cd "$ROOT"

set -a
[ -f "$ROOT/agente_arteris/.env" ] && source "$ROOT/agente_arteris/.env"
[ -f "$ROOT/agente_arteris/whatsapp/.env" ] && source "$ROOT/agente_arteris/whatsapp/.env"
set +a

if [ "$BUILD" = true ]; then
  docker compose -f "$COMPOSE" up -d --build
else
  docker compose -f "$COMPOSE" up -d
fi

echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Stack Docker em execução"
echo "══════════════════════════════════════════════════════════"
echo ""
echo "  Plataforma Arteris : http://localhost:3000/apresentacao"
echo "  API Arteris        : http://localhost:8001/docs"
echo "  Painel WhatsApp    : http://localhost:5174"
echo "  Evolution API      : http://localhost:8080"
echo ""
echo "  Status: docker compose -f agente_arteris/docker-compose.yml ps"
echo "  Logs:   docker compose -f agente_arteris/docker-compose.yml logs -f arteris-web"
echo "  Parar:  docker compose -f agente_arteris/docker-compose.yml down"
echo ""
