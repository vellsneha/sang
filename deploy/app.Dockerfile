# The API, the bots and the shop pages share one image.
FROM python:3.13-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright UV_PROJECT_ENVIRONMENT=/opt/venv
# Playwright's own Node needs libatomic on ARM.
RUN apt-get update -qq && apt-get install -y -qq libatomic1 >/dev/null && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv
WORKDIR /srv/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev && /opt/venv/bin/playwright install --with-deps chromium
ENV PATH=/opt/venv/bin:$PATH
COPY backend /srv/backend
