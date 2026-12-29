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
TG=""
# Telegram is polled from here; nothing is exposed. One process per bot.
for bot in poster:TELEGRAM_BOT_TOKEN shop:TELEGRAM_SHOP_BOT_TOKEN; do
  if grep -q "^${bot#*:}=." .env; then
    (cd backend && exec .venv/bin/python -m app.bot.telegram "${bot%:*}") &
    TG="$TG $!"
  fi
done
if grep -q '^KAPSO_API_KEY=.' .env; then
  # WhatsApp sandbox through Kapso, also polled from here.
  (cd backend && exec .venv/bin/python -m app.bot.kapso) &
  TG="$TG $!"
fi
if grep -q '^SHOP_PAGE=true' .env && [ -x var/tools/cloudflared ]; then
  # The shop web page, and a temporary public address for it alone.
  (cd backend && exec .venv/bin/python -m app.shop.web) &
  TG="$TG $!"
  # The address is left running when the app stops. A new one would make every customer confirm their phone again.
  if ! pgrep -f 'cloudflared tunnel .*127.0.0.1:8103' >/dev/null; then
    python3 -I -c 'import subprocess
log = open("var/tools/shop-tunnel.log", "wb")
subprocess.Popen(["var/tools/cloudflared", "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:8103"],
                 stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)'
  fi
else
  pkill -f 'cloudflared tunnel .*127.0.0.1:8103'
fi
trap 'kill $API $HOOK $TG 2>/dev/null' EXIT INT TERM
cd frontend
[ -d .next ] || NEXT_TELEMETRY_DISABLED=1 pnpm build
NEXT_TELEMETRY_DISABLED=1 node_modules/.bin/next start -H 127.0.0.1 -p 3100
