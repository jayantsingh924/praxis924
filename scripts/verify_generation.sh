#!/usr/bin/env bash
# End-to-end: framework -> index alpaca -> create lesson -> generate via API (HF) -> verify grounded.
set -euo pipefail
BASE="http://localhost:8000/api/v1"
PASS="${ADMIN_PASSWORD:?}"
DATASET="backend/data_source/datasets-vP52qFvYo0ML-alpaca-2025-07-02.json"
py(){ python -c "$1"; }

TOKEN=$(curl -fsS -X POST "$BASE/auth/token" -H 'Content-Type: application/json' \
  -d "{\"email\":\"jayantsingh924@gmail.com\",\"password\":\"$PASS\"}" | py 'import sys,json;print(json.load(sys.stdin)["access_token"])')
AUTH="Authorization: Bearer $TOKEN"

TECH=$(curl -fsS -X POST "$BASE/admin/technologies" -H "$AUTH" -H 'Content-Type: application/json' -d '{"name":"Gen Verify"}' | py 'import sys,json;print(json.load(sys.stdin)["id"])')
FW=$(curl -fsS -X POST "$BASE/admin/technologies/$TECH/frameworks" -H "$AUTH" -H 'Content-Type: application/json' -d '{"name":"Python Grounded"}' | py 'import sys,json;print(json.load(sys.stdin)["id"])')
echo "framework=$FW"

DS=$(curl -fsS -X POST "$BASE/admin/frameworks/$FW/datasource" -H "$AUTH" -F "file=@$DATASET;type=application/json" -F "name=alpaca" | py 'import sys,json;print(json.load(sys.stdin)["id"])')
echo "datasource=$DS — indexing..."
for i in $(seq 1 60); do
  S=$(curl -fsS "$BASE/admin/frameworks/$FW/datasources" -H "$AUTH" | py "import sys,json;d=[x for x in json.load(sys.stdin) if x['id']=='$DS'][0];print(d['status'],d['chunk_count'],d['embedded'])")
  echo "  [$i] $S"; [ "${S%% *}" = "ready" ] && break; [ "${S%% *}" = "failed" ] && exit 1; sleep 5
done

CID=$(curl -fsS -X POST "$BASE/admin/frameworks/$FW/content" -H "$AUTH" -H 'Content-Type: application/json' \
  -d '{"title":"Recursion in Python","topic":"recursion","level":"basic","source":{"topic":"recursion","note":"explain recursion in python"}}' \
  | py 'import sys,json;print(json.load(sys.stdin)["id"])')
echo "content=$CID — generating (HF, may take a few min)..."
curl -fsS -X POST "$BASE/admin/content/$CID/generate" -H "$AUTH" -o /dev/null -w "generate -> %{http_code}\n"

FULL=$(curl -fsS "$BASE/admin/content/$CID/full" -H "$AUTH")
echo "$FULL" | py 'import sys,json;d=json.load(sys.stdin);print("gen_status:",d["generation_status"]);print("sections:",len(d["sections"]));print("exercises:",len(d["exercises"]));s=d["sections"][0] if d["sections"] else {};print("first section score:",s.get("score"));print("first section preview:",(s.get("content") or "")[:200].replace(chr(10)," "))'
