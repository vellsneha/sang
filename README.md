# Sang

Marketing and ordering for an independent grocery store in India.

## What it does

**For the store owner**
- Manage products and approve selling prices.
- Make posters and stickers from a simple chat, in English, Hindi or Telugu.
- Receive pickup orders.

**For customers**
- Browse and order by typing or sending a voice note, in their own language.
- Repeat past orders.

AI helps understand messages, translate replies and design poster backgrounds. Names, prices and photos
always come from the store's own data. See [DATA_PRIVACY.md](DATA_PRIVACY.md).

## Status

An early version that runs on one computer. WhatsApp and online hosting are not set up yet.

## Built with

Python (FastAPI), PostgreSQL and Next.js, with Sarvam and Google Gemini for AI.

## Run it

Needs Docker, uv, pnpm and Google Chrome.

1. Copy `.env.example` to `.env` and fill it in.
2. `docker compose up -d`
3. In `backend/`: `uv sync`, `.venv/bin/alembic upgrade head`, then
   `.venv/bin/python -m app.cli create-user you@example.com "Your name" owner`
4. In `frontend/`: `pnpm install && pnpm build`
5. `./start.sh` and open http://127.0.0.1:3100

Tests: `.venv/bin/pytest` in `backend/`.
