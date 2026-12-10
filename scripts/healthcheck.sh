#!/usr/bin/env bash
# Проверка живости публичного контура. Подходит для cron/uptime-мониторинга:
# завершается с ненулевым кодом при любой ошибке.
#
#   ./scripts/healthcheck.sh https://calendar.example.com
set -euo pipefail

BASE="${1:-${PUBLIC_URL:-http://localhost:8080}}"
BASE="${BASE%/}"

fail() { echo "FAIL: $1" >&2; exit 1; }

url="$BASE/healthz"
body="$(curl -fsS --max-time 10 "$url")" || fail "$url"
echo "$body" | grep -q '"status":"ok"' || fail "$url: $body"

url="$BASE/api/v1/config"
curl -fsS --max-time 10 "$url" >/dev/null || fail "$url"

url="$BASE/keycloak/realms/krug/.well-known/openid-configuration"
curl -fsS --max-time 10 "$url" >/dev/null || fail "$url"

echo "OK: $BASE"
