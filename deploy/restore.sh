#!/usr/bin/env sh
set -eu

if [ "${2:-}" != "--confirm-restore" ]; then
  echo "用法：sh deploy/restore.sh deploy/backups/时间目录 --confirm-restore"
  echo "恢复会覆盖当前数据库和上传文件，请先停止写入并确认备份。"
  exit 1
fi

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
BACKUP_DIR=$1
cd "$ROOT_DIR"

test -f "$BACKUP_DIR/database.sql.gz"
test -f "$BACKUP_DIR/uploads.tar.gz"
(cd "$BACKUP_DIR" && sha256sum -c SHA256SUMS)

docker compose --env-file .env.production -f compose.prod.yml stop backend
gzip -dc "$BACKUP_DIR/database.sql.gz" \
  | docker compose --env-file .env.production -f compose.prod.yml exec -T db \
      sh -c 'exec mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"'
cat "$BACKUP_DIR/uploads.tar.gz" \
  | docker compose --env-file .env.production -f compose.prod.yml run --rm -T backend \
      tar -C /app -xzf -
docker compose --env-file .env.production -f compose.prod.yml start backend

echo "恢复完成，请执行健康检查和人工数据抽查。"
