#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.npm-global/bin:$PATH"

MODE_FLAG="--local"
if [[ -n "${SYNAPSE_API_KEY:-}" && "${SYNAPSE_HOSTED:-0}" == "1" ]]; then
  MODE_FLAG=""
  echo "☁️  Building Synapse MCP servers in HOSTED mode..."
else
  export SYNAPSE_LLM_PROVIDER="${SYNAPSE_LLM_PROVIDER:-ollama}"
  export SYNAPSE_TELEMETRY=0
  echo "⚡ Building Synapse MCP servers in LOCAL mode..."
fi

echo "1/2 Building Plant MES MCP server (4 curated endpoints of 9)..."
cd "$ROOT_DIR/systems/plant-mes"
rm -f synapse_auto_server*.py hot_swap_routes.py
synapse build $MODE_FLAG --auto --discover \
  --endpoints "GET /api/lots/{lot_id}/genealogy,GET /api/parts/{part_number}/clean-stock,GET /api/lines/status,GET /api/shipments/{asn_id}/manifest" \
  --base-url "${PLANT_MES_URL:-http://127.0.0.1:8201}" -y

echo "2/2 Building Warranty QMS MCP server (4 curated read endpoints of 9)..."
cd "$ROOT_DIR/systems/warranty-qms"
# Park custom server temporarily so Synapse scans only original legacy app source
if [[ -f execute_containment_workflow_server.py ]]; then
  mv execute_containment_workflow_server.py /tmp/_autopulse_custom_parked.py
fi
rm -f synapse_auto_server*.py
synapse build $MODE_FLAG --auto --discover \
  --endpoints "GET /api/warranty/by-shipment/{asn_id},GET /api/contracts/oem/{oem_code}/sla,GET /api/qms/holds,GET /api/warranty/summary/trending-dtcs" \
  --base-url "${WARRANTY_QMS_URL:-http://127.0.0.1:8202}" -y
if [[ -f /tmp/_autopulse_custom_parked.py ]]; then
  mv /tmp/_autopulse_custom_parked.py execute_containment_workflow_server.py
fi

echo "✅ Both Synapse Auto MCP servers + Custom workflow server ready!"
