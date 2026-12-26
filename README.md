# Sang

Marketing and ordering for an independent grocery store in India. The store's billing software (POS) remains the source of truth for billing.

## What it does

**For the store owner**
- Import the stock list, edit products and add photos (with local background removal).
- Approve selling prices. Nothing is published without approval, and no price is changed automatically.
- Make Status images and broadcast stickers, from the web pages or by chat ("sugar 1kg 50, sankranti").
  Posters are in English, Hindi or Telugu. Edit one by replying to it.
- Accept pickup orders.

**For customers** (shop chat)
- Search, browse, fill a cart and order for pickup; pay at the store.
- Type or send a voice note in any Indian language or English. Replies come back in the same language,
  with a voice note where Sarvam has a voice for it.
- Returning customers are recognised, and can see and repeat past orders.

Posters are drawn by the app, so names, prices and photos come from the store's own data. AI is used to
understand messages, translate replies and paint poster backgrounds. See [DATA_PRIVACY.md](DATA_PRIVACY.md).

## Status

A first stage, running on one computer. Before real customers use it:

- **WhatsApp:** only the owner's poster chat is connected in code, and it has not been tried with a real
  account. The customer chat works in the built-in test chat only.
- **Hosting:** there is no HTTPS or public address yet.
- **Backups:** none are automatic. Data lives in the Docker volume `sang_sang-pgdata` and in `var/`.
- **Wording:** translations need checking by native speakers.

## Stack

FastAPI, SQLAlchemy and PostgreSQL 16; Next.js and Tailwind. Posters are drawn with Playwright and Chrome.
Sarvam (chat, speech, translation) and Google Gemini (backgrounds) are optional.

The database has two schemas: `core` (catalogue, prices, customers, orders) and `marketing` (approved offers,
campaigns, backgrounds). Marketing code connects with an account that cannot read `core`.

## Setup

Needs Docker, [uv](https://docs.astral.sh/uv/), pnpm and Google Chrome.

1. Copy `.env.example` to `.env` and fill it in.
2. `docker compose up -d`
3. In `backend/`: `uv sync`, then `.venv/bin/alembic upgrade head`
4. `.venv/bin/python -m app.cli create-user you@example.com "Your name" owner`
5. In `frontend/`: `pnpm install && pnpm build`
6. `./start.sh`, open http://127.0.0.1:3100 and import your stock list on the Imports page.

Another store with its own owner: `.venv/bin/python -m app.cli create-store "Store name" owner@example.com "Name"`

Removing photo backgrounds needs `isnet-general-use.onnx` (from the rembg project's releases) in `var/models/`.

## Tests

In `backend/`:

```sh
.venv/bin/pytest                # uses the separate sang_test database
.venv/bin/python tests/e2e.py   # browser test
uvx ruff check .
```

## Data

Do not commit real store data: stock exports, invoices or customer details. `data/`, `var/`, `.env` and
`*.chr` are ignored by git.

Posters are kept for 30 days, and each chat poster keeps its latest 3 versions. Backgrounds, approved
prices and campaign wording are kept.
