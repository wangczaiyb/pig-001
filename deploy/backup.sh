#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT_DIR"

STAMP=$(date +%Y%m%d_%H%M%S)
DEST="deploy/backups/$STAMP"
mkdir -p "$DEST"

docker compose --env-file .env.production -f compose.prod.yml exec -T db \
  sh -c 'exec mysqldump --single-transaction --routines --triggers -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  | gzip > "$DEST/database.sql.gz"

docker compose --env-file .env.production -f compose.prod.yml exec -T backend \
  tar -C /app -czf - uploads > "$DEST/uploads.tar.gz"

cp .env.production.example "$DEST/environment-template.txt"
sha256sum "$DEST/database.sql.gz" "$DEST/uploads.tar.gz" > "$DEST/SHA256SUMS"

find deploy/backups -mindepth 1 -maxdepth 1 -type d -mtime +30 -exec rm -rf {} \;
echo "备份完成：$DEST"
