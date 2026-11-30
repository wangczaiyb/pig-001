#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT_DIR"

python3 deploy/preflight.py
docker compose --env-file .env.production -f compose.prod.yml up -d --build
docker compose --env-file .env.production -f compose.prod.yml ps

echo "部署已启动。请由服务器反向代理将 HTTPS 域名转发到 .env.production 中的 HTTP_PORT。"
