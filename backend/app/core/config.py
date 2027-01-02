import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip())


_load_env()

STORE_NAME = os.environ.get("STORE_NAME", "")
STORE_ADDRESS = os.environ.get("STORE_ADDRESS", "")  # shown to customers; left out until set
STORE_PHONE = os.environ.get("STORE_PHONE", "")
VAR_DIR = Path(os.environ.get("SANG_VAR_DIR", ROOT / "var"))
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
SESSION_HOURS = 12
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def telegram_owners() -> list[str]:
    """The Telegram IDs with the owner's full access, from TELEGRAM_OWNER_ID (commas between several)."""
    return [i for i in re.split(r"[,\s]+", os.environ.get("TELEGRAM_OWNER_ID", "")) if i]


def database_url(name: str) -> str:
    """name is CORE or MARKETING. Tests override these to point at sang_test."""
    return os.environ[f"{name}_DATABASE_URL"]
