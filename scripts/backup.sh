#!/usr/bin/env bash
# Бэкап БД приложения и загруженных обложек. Запускать из каталога compose
# (на сервере или локально). Результат — сжатые дампы в $BACKUP_DIR.
#
# Пример cron (ежедневно в 03:15):
#   15 3 * * * cd /opt/calendar && ./scripts/backup.sh >> backups/backup.log 2>&1
set -euo pipefail

cd "$(dirname "$0")/.."

[ -f .env ] || { echo "Нет .env рядом с docker-compose.yml"; exit 1; }
set -a; . ./.env; set +a

BACKUP_DIR="${BACKUP_DIR:-$PWD/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
PG_USER="${POSTGRES_USER:-calendar}"
PG_DB="${POSTGRES_DB:-calendar}"
STAMP="$(date +%Y%m%d-%H%M%S)"

mkdir -p "$BACKUP_DIR"

echo "→ Дамп БД ($PG_DB)"
docker compose exec -T db pg_dump -U "$PG_USER" "$PG_DB" |
  gzip > "$BACKUP_DIR/db-$STAMP.sql.gz"

echo "→ Архив загруженных файлов"
docker compose exec -T api tar -czf - -C /data uploads > "$BACKUP_DIR/uploads-$STAMP.tar.gz"

echo "→ Очистка бэкапов старше $RETENTION_DAYS дней"
find "$BACKUP_DIR" -maxdepth 1 -type f \
  \( -name 'db-*.sql.gz' -o -name 'uploads-*.tar.gz' \) \
  -mtime "+$RETENTION_DAYS" -print -delete

echo "Готово: $BACKUP_DIR (db-$STAMP.sql.gz, uploads-$STAMP.tar.gz)"
