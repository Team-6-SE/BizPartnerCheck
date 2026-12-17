
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app

ENV UV_NO_DEV=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Security fixes of the operating system packages (openssl, gnutls, …) that came out
# after the base image was built (SCRUM-240: Trivy found critical ones with fixes).
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./

# No download cache in the image: it only adds size (and duplicate packages to scan).
RUN uv sync --locked --no-dev --no-install-project && rm -rf /root/.cache/uv

COPY app ./app
COPY alembic.ini ./alembic.ini

# Run as an ordinary user, not root (SCRUM-240): a bug in the app cannot change the
# image or the installed packages.
RUN useradd --system --create-home --uid 10001 app && chown -R app:app /app
USER app

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
