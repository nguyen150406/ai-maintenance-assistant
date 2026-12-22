# Backend image for local development, tests and the demo (system-design.md §6).
FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# /repo/backend keeps the repository layout, so contracts/, data/ and docs/ resolve the same
# way as on a laptop (app/core/settings.py REPO_ROOT). Compose mounts them read-only.
WORKDIR /repo/backend

# Dependencies first, so code edits do not reinstall them. Dev tools are kept: the same
# image runs pytest (`docker compose run --rm backend pytest`).
COPY pyproject.toml uv.lock ./
ARG UV_EXTRAS=""
RUN uv sync --locked --no-install-project $UV_EXTRAS

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

# Photo uploads (UPLOAD_DIR). Created here so a named volume inherits the owner.
# Same for the Hugging Face cache of the real agent.
RUN useradd --create-home --uid 1000 ama && mkdir -p /data/uploads /home/ama/.cache/huggingface \
    && chown -R ama /data/uploads /home/ama/.cache
USER ama
ENV UPLOAD_DIR=/data/uploads

EXPOSE 8000
# The web proxy reuses connections: the default of 5 s closes them under it (ECONNRESET, a 500 for the user).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --timeout-keep-alive 75"]
