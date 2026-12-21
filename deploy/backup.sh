#!/bin/sh
# Daily backup of the orders DB, keeping the last 14. Run from the repo root on the server, e.g. via cron:
#   15 3 * * * cd /home/ubuntu/astro-app && sh deploy/backup.sh >> backups/backup.log 2>&1
set -e
mkdir -p backups
[ -f backend/data/orders.db ] || { echo "no orders.db yet"; exit 0; }
name="orders-$(date +%F).db"
# .backup is safe while the app is writing; it runs inside the api container, which has sqlite3.
# (backend/data is owned by root on the host, so copy out with docker compose cp rather than mv.)
docker compose exec -T api sqlite3 /app/data/orders.db ".backup /tmp/$name"
docker compose cp "api:/tmp/$name" "backups/$name"
docker compose exec -T api rm -f "/tmp/$name"
ls -1t backups/orders-*.db | tail -n +15 | xargs -r rm --
echo "$(date -Is) saved backups/$name"
