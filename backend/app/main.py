import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.auth import service as auth
from app.bot import routes as bot
from app.catalog import routes as catalog
from app.db.marketing import Session as MarketingSession
from app.marketing import cleanup
from app.marketing import routes as marketing
from app.publishing import routes as publishing
from app.shop import routes as shop



def _clean() -> None:
    try:
        with MarketingSession() as db:
            cleanup.old_posters(db)
    except Exception:
        logging.getLogger("uvicorn.error").exception("Poster cleanup failed")


async def _daily() -> None:
    while True:
        await asyncio.to_thread(_clean)
        await asyncio.sleep(86400)


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(_daily())  # at start, then once a day
    yield
    task.cancel()


app = FastAPI(title="Sang", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
app.include_router(auth.router)
for module in (catalog, publishing, marketing, bot, shop):
    app.include_router(module.router, dependencies=[Depends(auth.authenticate)])
