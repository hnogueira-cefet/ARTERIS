#!/usr/bin/env bash
# Conecta instância WhatsApp na Evolution API (exibe QR code).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WHATSAPP_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$WHATSAPP_DIR"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

: "${EVOLUTION_API_URL:?Defina EVOLUTION_API_URL no .env}"
: "${EVOLUTION_API_KEY:?Defina EVOLUTION_API_KEY no .env}"
: "${INSTANCE_NAME:=${EVOLUTION_INSTANCE_NAME:-arteris}}"

BASE="${EVOLUTION_API_URL%/}"
QR_FILE="$WHATSAPP_DIR/data/qrcode-${INSTANCE_NAME}.png"

echo "==> Aguardando Evolution API em ${BASE}..."
for _ in $(seq 1 45); do
  if curl -sf "${BASE}" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

echo "==> Criando instância '${INSTANCE_NAME}' (se não existir)..."
curl -s -X POST "${BASE}/instance/create" \
  -H "apikey: ${EVOLUTION_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "{\"instanceName\": \"${INSTANCE_NAME}\", \"integration\": \"WHATSAPP-BAILEYS\", \"qrcode\": true}" \
  | head -c 500
echo ""

echo ""
echo "==> Obtendo QR Code..."
curl -s "${BASE}/instance/connect/${INSTANCE_NAME}" \
  -H "apikey: ${EVOLUTION_API_KEY}" \
  -o /tmp/evo-qr.json

python3 <<PY
import json, base64, os
qr_file = "${QR_FILE}"
with open("/tmp/evo-qr.json") as f:
    d = json.load(f)
b64 = (d.get("base64") or "").split(",")[-1]
if b64:
    os.makedirs(os.path.dirname(qr_file), exist_ok=True)
    with open(qr_file, "wb") as f:
        f.write(base64.b64decode(b64))
    print(f"QR salvo em: {qr_file}")
else:
    state = d.get("instance", {}).get("state") or d.get("state", "")
    if state in ("open", "connected"):
        print("Instância já conectada — QR não necessário.")
    else:
        print("QR não gerado. Resposta:", json.dumps(d)[:300])
PY

if [ -f "$QR_FILE" ]; then
  open "$QR_FILE" 2>/dev/null || xdg-open "$QR_FILE" 2>/dev/null || true
fi

if [ -n "${WEBHOOK_URL:-}" ]; then
  echo ""
  echo "Webhook sugerido: ${WEBHOOK_URL}"
else
  echo ""
  echo "Configure o webhook da instância para:"
  echo "  http://SEU_HOST:3001/api/webhook/evolution"
fi
