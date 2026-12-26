import os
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
VAR_DIR = Path(os.environ.get("SANG_VAR_DIR", ROOT / "var"))
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"
SESSION_HOURS = 12
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def database_url(name: str) -> str:
    """name is CORE or MARKETING. Tests override these to point at sang_test."""
    return os.environ[f"{name}_DATABASE_URL"]
