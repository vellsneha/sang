#!/bin/sh
# A copy of the database every night; the last 14 are kept.
set -e
cd "$(dirname "$0")"
mkdir -p ../backups && chmod 700 ../backups
file="../backups/sang-$(date +%F).dump"
docker compose --env-file ../.env -f compose.yml exec -T db pg_dump -Fc -U postgres sang > "$file.part"
mv "$file.part" "$file"
find ../backups -name 'sang-*.dump' -mtime +14 -delete
