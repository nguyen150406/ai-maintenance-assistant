# Backend image for local development, tests and the demo (system-design.md §6).
FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies first, so code edits do not reinstall them. Dev tools are kept: the same
# image runs pytest (`docker compose run --rm backend pytest`).
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY app ./app

RUN useradd --create-home --uid 1000 ama
USER ama

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
