#!/bin/sh
# Send this folder's code to the server and restart what changed.
#     deploy/push.sh opc@SERVER_ADDRESS
# Data, photos and .env on the server are left alone.
set -e
cd "$(dirname "$0")/.."
server="$1"
[ -n "$server" ] || { echo "usage: deploy/push.sh user@server"; exit 1; }
key="${SANG_SSH_KEY:-$HOME/.ssh/sang_oracle}"
rsync -az --delete -e "ssh -i $key" --exclude node_modules --exclude .next --exclude .venv --exclude __pycache__ \
  --exclude .pytest_cache --exclude .ruff_cache --exclude '*.tsbuildinfo' \
  backend frontend infra deploy "$server:sang/"
ssh -i "$key" "$server" 'cd sang/deploy && docker compose --env-file ../.env up -d --build --remove-orphans'
