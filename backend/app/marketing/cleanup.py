"""Posters are kept for 30 days, and only the latest 3 versions of each.
Backgrounds, approved prices and campaign wording are never removed here."""

import json
import time
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import VAR_DIR
from app.db.models_marketing import Asset

DAYS = 30
VERSIONS = 3


def old_posters(db: Session) -> None:
    """Campaign posters and chat posters older than 30 days."""
    old = db.scalars(select(Asset).where(Asset.created_at < func.localtimestamp() - timedelta(days=DAYS))).all()
    files = [VAR_DIR / "assets" / a.file_name for a in old]
    if old:
        db.execute(delete(Asset).where(Asset.id.in_([a.id for a in old])))
        db.commit()
    cutoff = time.time() - DAYS * 86400
    files += [f for name in ("bot", "assets")  # assets: also files left behind by redrawing
              for f in (VAR_DIR / name).glob("*") if f.is_file() and f.stat().st_mtime < cutoff]
    for file in files:
        file.unlink(missing_ok=True)


def old_versions(store_id: int, root: str) -> None:
    """Keep the newest versions of one chat poster."""
    versions = []
    for path in (VAR_DIR / "bot").glob(f"{store_id}-*.json"):
        note = json.loads(path.read_text())
        if note.get("root") == root:
            versions.append((note.get("at", 0), path))
    for _, path in sorted(versions, reverse=True)[VERSIONS:]:
        for suffix in (".png", ".webp", ".json"):
            path.with_suffix(suffix).unlink(missing_ok=True)
