#!/usr/bin/env bash
# Собирает образы стека локально, передаёт их по SSH и перезапускает compose.
# На сервере нужны docker + docker compose v2, каталог composePath с
# docker-compose.yml, infra/ и .env.
# Параметры берутся из .deploy.yml (пример — .deploy.example.yml).
set -euo pipefail

cd "$(dirname "$0")/.."

command -v docker >/dev/null || { echo "docker не установлен"; exit 1; }
command -v python3 >/dev/null || { echo "python3 не установлен"; exit 1; }
[ -f .deploy.yml ] || { echo "Нет .deploy.yml — скопируйте .deploy.example.yml"; exit 1; }

get() { python3 scripts/yaml_get.py "$1" .deploy.yml; }

PREFIX="$(get imagePrefix 2>/dev/null || true)"
PREFIX="${PREFIX:-plans}"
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
IMAGES=("$PREFIX-api:local" "$PREFIX-worker:local" "$PREFIX-web:local")

echo "→ Сборка образов"
docker compose build api worker web

echo "→ Отправка образов на $SSH_HOST"
docker save "${IMAGES[@]}" | "${ssh_cmd[@]}" "$SSH_HOST" docker load

echo "→ Перезапуск на сервере ($REMOTE_DIR)"
"${ssh_cmd[@]}" "$SSH_HOST" \
  "cd '$REMOTE_DIR' && IMAGE_PREFIX='$PREFIX' docker compose up -d --remove-orphans"

echo "→ Готово${SERVER_URL:+: $SERVER_URL}"
