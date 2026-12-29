# Sang

Helping neighbourhood grocery stores sell more, and making shopping as easy as a chat.

**Website:** https://sang-ai.netlify.app/

## What it does

**Store owners**
- Keep stock details organised in one place.
- Take orders online and grow sales.
- Create customised marketing and stay in control of it.

**Customers**
- Shop on WhatsApp as easily as chatting with a friend, by text or voice, in their own language.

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

The front page is a public marketing page; store staff sign in at `/login`. To change the number behind its
demo buttons, put `NEXT_PUBLIC_DEMO_PHONE=` with the country code in `frontend/.env.local`, then build again.

Tests: `.venv/bin/pytest` in `backend/`.
