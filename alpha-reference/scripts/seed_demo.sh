#!/usr/bin/env bash
# Reset Sandhi to a fresh, plausible demo database.
# Stops containers, wipes sandhi.db, re-seeds, restarts, verifies.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "→ Stopping containers..."
docker-compose down

echo "→ Wiping sandhi.db..."
rm -f sandhi.db

echo "→ Activating venv and running seed script..."
# shellcheck disable=SC1091
source .venv/bin/activate
python scripts/generate_test_data.py

echo "→ Starting containers..."
docker-compose up -d

echo "→ Waiting for backend to be healthy..."
for i in {1..20}; do
  if curl -sf http://localhost:8001/api/now >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

COUNT=$(curl -s http://localhost:8001/api/clients \
  | python3 -c 'import sys,json; print(len(json.load(sys.stdin)))')

echo ""
echo "✓ Seeded $COUNT clients."
echo "  Open http://localhost in a browser → Comms tab to verify."
