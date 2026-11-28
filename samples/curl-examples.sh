#!/usr/bin/env bash
# Примеры запросов. Сценарий должен быть активен (production URL)
# или запущен через "Listen for test event" (/webhook-test/lead).

set -euo pipefail
URL="${1:-http://localhost:5678/webhook/lead}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "Hot lead"
curl -sS -X POST "$URL" -H "Content-Type: application/json" --data @"$ROOT/samples/lead_hot.json"
echo

echo "Warm lead"
curl -sS -X POST "$URL" -H "Content-Type: application/json" --data @"$ROOT/samples/lead_warm.json"
echo

echo "Invalid lead (ожидается HTTP 400)"
curl -sS -X POST "$URL" -H "Content-Type: application/json" --data @"$ROOT/samples/lead_invalid.json" || true
echo
