# Sang

Helping neighbourhood grocery stores sell more, and making shopping as easy as a chat.

**Website:** https://sang-ai.netlify.app/

*Built for the Sarvam year-end hackathon.*

## Try it

| Demo | Link |
|---|---|
| Shop by text or voice, in your language | https://t.me/sangai_shop_bot |
| Make an offer poster by chat | https://t.me/sangai_bot |

**See the owner's side too:** order something in the shop, then send `manage` to the poster bot. You get your own
demo shop with its orders, products and offers.

Both are public demos on Telegram, limited to 20 items. Tap **Start**, then try `sugar 1kg` in the shop, or
`sugar 1kg 50` in the poster maker.

## The problem

Neighbourhood grocery stores lose customers to apps, but cannot build one. Their customers already chat, often
by voice, in their own language. Sang gives the store that chat.

## What it does

**Customers**
- Order by text or voice note, in their own language, and get replies they can read or hear.
- Or browse with photos and prices on a shop page, then pick up and pay at the store.

**Store owners**
- Make offer posters in English, Hindi or Telugu just by saying what is on offer.
- Manage products, offers and incoming orders from their phone.

## How Sarvam is used

- **Chat model:** understands loosely worded, mixed-language orders and poster requests.
- **Speech to text:** reads voice notes.
- **Translation and text to speech:** replies in the customer's language, aloud where possible.

The AI reads and suggests; the app decides. Prices and stock come from the store's own records, and the owner
approves every offer. Personal details and prices are filtered out of customers' typed messages first. Details: [DATA_PRIVACY.md](DATA_PRIVACY.md).

## Status

A working demo, hosted online. WhatsApp runs in test mode only, for a registered test phone.

## Built with

Sarvam AI, Python (FastAPI), PostgreSQL, Next.js and Docker, with Google Gemini for poster backgrounds.

## Run it

Needs Docker, uv, pnpm and Google Chrome.

1. Copy `.env.example` to `.env` and fill it in.
2. `docker compose up -d`
3. In `backend/`: `uv sync`, `.venv/bin/alembic upgrade head`, then
   `.venv/bin/python -m app.cli create-user you@example.com "Your name" owner`
4. In `frontend/`: `pnpm install && pnpm build`
5. `./start.sh` and open http://127.0.0.1:3100

For a server, `deploy/` has the Docker setup; `deploy/push.sh user@server` sends updates.

The front page is a public marketing page; store staff sign in at `/login`. To change the number behind its
demo buttons, put `NEXT_PUBLIC_DEMO_PHONE=` with the country code in `frontend/.env.local`, then build again.

Tests: `.venv/bin/pytest` in `backend/`.
