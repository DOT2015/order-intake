#!/bin/sh
# Daily backup, 14 kept.
set -e
cd "$(dirname "$0")"
mkdir -p backups
file="backups/orders-$(date +%F).sql"
docker compose exec -T db pg_dump -U orders orders > "$file.tmp"
mv "$file.tmp" "$file"
find backups -name '*.sql' -mtime +14 -delete
