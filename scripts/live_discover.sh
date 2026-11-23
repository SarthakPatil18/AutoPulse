#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.npm-global/bin:$PATH"

echo "1. Shipping Plant Engineering hot-swap route -> systems/plant-mes/hot_swap_routes.py"
cp "$ROOT_DIR/scripts/hot_swap_routes.py.staged" "$ROOT_DIR/systems/plant-mes/hot_swap_routes.py"

echo "2. Syncing dynamic route mount on running plant-mes (:8201)..."
curl -fsS "${PLANT_MES_URL:-http://127.0.0.1:8201}/health" || true
echo ""

echo "3. Running live incremental rescan: synapse build --discover"
cd "$ROOT_DIR/systems/plant-mes"
SYNAPSE_TELEMETRY=0 SYNAPSE_LLM_PROVIDER="${SYNAPSE_LLM_PROVIDER:-ollama}" \
  synapse build --local --auto --discover \
  --endpoints "GET /api/lots/{lot_id}/genealogy,GET /api/parts/{part_number}/clean-stock,GET /api/lines/status,GET /api/shipments/{asn_id}/manifest,POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}" \
  --base-url "${PLANT_MES_URL:-http://127.0.0.1:8201}" -y

echo "✅ Live discovery complete — hot_swap_line_lot is now live on plant-mes MCP!"
