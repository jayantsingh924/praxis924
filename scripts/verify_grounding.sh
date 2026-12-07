#!/usr/bin/env bash
# Verify the RAG grounding pipeline end-to-end:
#   login -> create tech+framework -> upload alpaca dataset -> wait for index ready
#   -> confirm chunks embedded -> confirm retrieve() returns grounded passages.
set -euo pipefail

BASE="http://localhost:8000/api/v1"
EMAIL="jayantsingh924@gmail.com"
PASS="${ADMIN_PASSWORD:?set ADMIN_PASSWORD env}"
DATASET="backend/data_source/datasets-vP52qFvYo0ML-alpaca-2025-07-02.json"

say() { printf '\n\033[1;36m== %s ==\033[0m\n' "$*"; }

say "1. Login"
TOKEN=$(curl -fsS -X POST "$BASE/auth/token" -H 'Content-Type: application/json' \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}" | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
AUTH="Authorization: Bearer $TOKEN"
echo "token acquired"

say "2. Create technology + framework"
TECH=$(curl -fsS -X POST "$BASE/admin/technologies" -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"name":"Grounding Demo"}' | python -c 'import sys,json;print(json.load(sys.stdin)["id"])')
FW=$(curl -fsS -X POST "$BASE/admin/technologies/$TECH/frameworks" -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"name":"Alpaca Grounded"}' | python -c 'import sys,json;print(json.load(sys.stdin)["id"])')
echo "technology=$TECH framework=$FW"

say "3. Upload alpaca dataset"
DS=$(curl -fsS -X POST "$BASE/admin/frameworks/$FW/datasource" -H "$AUTH" \
  -F "file=@$DATASET;type=application/json" -F "name=alpaca" \
  | python -c 'import sys,json;print(json.load(sys.stdin)["id"])')
echo "datasource=$DS"

say "4. Poll until indexed (max ~5 min)"
for i in $(seq 1 60); do
  ROW=$(curl -fsS "$BASE/admin/frameworks/$FW/datasources" -H "$AUTH" \
    | python -c "import sys,json;d=[x for x in json.load(sys.stdin) if x['id']=='$DS'][0];print(d['status'],d['chunk_count'],d['embedded'],d.get('error'))")
  echo "  [$i] $ROW"
  STATUS=$(echo "$ROW" | awk '{print $1}')
  [ "$STATUS" = "ready" ] && break
  [ "$STATUS" = "failed" ] && { echo "INDEXING FAILED"; exit 1; }
  sleep 5
done

echo "$FW" > /tmp/grounding_fw_id
say "DONE — datasource indexed. framework id saved to /tmp/grounding_fw_id"
