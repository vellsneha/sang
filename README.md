# Sang — Grocery Store Intelligence & Marketing Platform

A single-store pricing intelligence and marketing tool for an independent grocery store in India, with DMart and Star Bazaar as the first competitors. The store's POS remains the source of truth for billing.

**Status:** foundation and marketing studio built. Pricing intelligence, analytics and sales import are not built yet.

| Document | Contents |
|---|---|
| [DATA_PRIVACY.md](DATA_PRIVACY.md) | What may leave the system and how that is enforced |

## Run
Needs Docker Desktop, uv, pnpm and Google Chrome (used to draw posters).

```
./start.sh          # then open http://127.0.0.1:3100
```
The owner login is `owner@store.local`; its password is `DEV_OWNER_PASSWORD` in `.env`.

## First-time setup on another machine
1. Create `.env` with `POSTGRES_PASSWORD`, `CORE_DB_PASSWORD`, `MARKETING_DB_PASSWORD`, `CORE_DATABASE_URL`, `MARKETING_DATABASE_URL` (see `backend/app/core/config.py` and `infra/init-db.sh`; database `sang` on port 5433, roles `sang_core` and `sang_marketing`), and `COOKIE_SECURE=false` for local HTTP only.
2. `docker compose up -d`
3. In `backend/`: `uv sync && .venv/bin/alembic upgrade head`
4. `.venv/bin/python -m app.cli create-user you@example.com "Name" owner`
5. In `frontend/`: `pnpm install && pnpm build`
6. Import `data/catalogue.csv` on the Imports page.

## Tests
In `backend/`: `.venv/bin/pytest` and `.venv/bin/python tests/e2e.py`. Both use the separate `sang_test` database.

## Not ready for real customers yet
- Runs on this computer only; no HTTPS, so phones cannot reach it.
- No backups. Data lives in the Docker volume `sang_sang-pgdata` and `var/`.
- Telugu and Hindi wording needs a fluent reviewer.

**Do not put real store data (POS exports, invoices, customer details) in this repository.** Development and tests use synthetic data. The POS export (`*.chr`) and `data/` are git-ignored.

Posters are kept for 30 days, and each chat poster keeps its latest 3 versions. Backgrounds, approved prices and campaign wording are kept.
