#!/usr/bin/env bash
# Собирает образы стека локально, передаёт их по SSH, синхронизирует infra/
# и перезапускает compose. После старта применяет настройки realm (тема,
# регистрация, SMTP) к запущенному Keycloak и проверяет health.
# Параметры берутся из .deploy.yml (пример — .deploy.example.yml).
set -euo pipefail

cd "$(dirname "$0")/.."

command -v docker >/dev/null || { echo "docker не установлен"; exit 1; }
command -v python3 >/dev/null || { echo "python3 не установлен"; exit 1; }
[ -f .deploy.yml ] || { echo "Нет .deploy.yml — скопируйте .deploy.example.yml"; exit 1; }

get() { python3 scripts/yaml_get.py "$1" .deploy.yml; }

PREFIX="$(get imagePrefix 2>/dev/null || true)"
PREFIX="${PREFIX:-krug}"
SSH_HOST="$(get remoteDocker.sshHost)"
PEM="$(get remoteDocker.pemPath || true)"
REMOTE_DIR="$(get remoteDocker.composePath)"
SERVER_URL="$(get remoteDocker.serverUrl || true)"

[ -n "$SSH_HOST" ] && [ -n "$REMOTE_DIR" ] || {
  echo "Заполните remoteDocker.sshHost и remoteDocker.composePath в .deploy.yml"
  exit 1
}

ssh_cmd=(ssh -o StrictHostKeyChecking=accept-new)
[ -n "$PEM" ] && ssh_cmd+=(-i "$PEM")

export IMAGE_PREFIX="$PREFIX"
IMAGES=("$PREFIX-api:local" "$PREFIX-web:local")

echo "→ Сборка образов"
docker compose build api web

echo "→ Отправка образов на $SSH_HOST"
docker save "${IMAGES[@]}" | "${ssh_cmd[@]}" "$SSH_HOST" docker load

echo "→ Синхронизация infra/ и docker-compose.yml"
tar -czf - infra docker-compose.yml |
  "${ssh_cmd[@]}" "$SSH_HOST" "mkdir -p '$REMOTE_DIR' && tar -xzf - -C '$REMOTE_DIR'"

echo "→ Перезапуск на сервере ($REMOTE_DIR)"
"${ssh_cmd[@]}" "$SSH_HOST" \
  "cd '$REMOTE_DIR' && IMAGE_PREFIX='$PREFIX' docker compose up -d --remove-orphans"

echo "→ Применение настроек Keycloak (realm, тема, SMTP)"
REALM_B64="$(python3 scripts/realm_settings.py | base64 | tr -d '\n')"
"${ssh_cmd[@]}" "$SSH_HOST" "cd '$REMOTE_DIR' && KREALM_B64='$REALM_B64' bash -s" <<'REMOTE'
set -euo pipefail
set -a; . ./.env; set +a

printf '%s' "$KREALM_B64" | base64 -d > /tmp/krug-realm.json
trap 'rm -f /tmp/krug-realm.json' EXIT

for _ in $(seq 1 60); do
  if docker compose exec -T keycloak bash -c '(exec 3<>/dev/tcp/127.0.0.1/8080) 2>/dev/null'; then
    break
  fi
  sleep 2
done

docker compose exec -T \
  -e KEYCLOAK_ADMIN_USER -e KEYCLOAK_ADMIN_PASSWORD \
  keycloak bash -c '
  set -e
  cat > /tmp/krug-realm.json
  /opt/keycloak/bin/kcadm.sh config credentials \
    --server http://localhost:8080/keycloak --realm master \
    --user "$KEYCLOAK_ADMIN_USER" --password "$KEYCLOAK_ADMIN_PASSWORD" >/dev/null
  /opt/keycloak/bin/kcadm.sh update realms/krug -f /tmp/krug-realm.json
  /opt/keycloak/bin/kcadm.sh update realms/krug/users/profile \
    -f /opt/keycloak/data/user-profile.json
  rm -f /tmp/krug-realm.json
' < /tmp/krug-realm.json

echo "→ Проверка health"
docker compose exec -T web wget -qO- http://127.0.0.1/healthz
echo
REMOTE

echo "→ Готово${SERVER_URL:+: $SERVER_URL}"
