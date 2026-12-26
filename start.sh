#!/bin/sh
# Start the database, API and web app. Ctrl+C stops the API and web app.
set -e
cd "$(dirname "$0")"
docker info >/dev/null 2>&1 || { echo "Start Docker Desktop first."; exit 1; }
docker compose up -d --wait
(cd backend && .venv/bin/alembic upgrade head && exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8100) &
API=$!
HOOK=""
if grep -q '^WHATSAPP_TOKEN=.' .env; then
  # WhatsApp's address, on its own port. Only this port may be exposed to the internet.
  (cd backend && exec .venv/bin/uvicorn app.bot.webhook:app --host 127.0.0.1 --port 8101 --no-access-log) &
  HOOK=$!
fi
trap 'kill $API $HOOK 2>/dev/null' EXIT INT TERM
cd frontend
[ -d .next ] || NEXT_TELEMETRY_DISABLED=1 pnpm build
NEXT_TELEMETRY_DISABLED=1 node_modules/.bin/next start -H 127.0.0.1 -p 3100
