# Praxis924 backend — production image.
# Multi-stage build with uv: dependencies are resolved from the lockfile in a
# builder layer, then the resulting virtualenv is copied into a slim runtime
# that runs as an unprivileged user with a container healthcheck.

# ---- Builder: resolve & install dependencies into a venv ---------------------
FROM ghcr.io/astral-sh/uv:python3.14-alpine AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

# Build tools for any native wheels that lack a musl build.
RUN apk add --no-cache build-base postgresql-dev

# Install dependencies first (this layer is cached unless the lockfile changes),
# excluding dev deps and the project itself for a smaller, faster image.
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# ---- Runtime: slim image with just the venv + application code ---------------
FROM python:3.14-alpine AS runner

WORKDIR /app

# Build identity — baked at image build, read by GET /health. Pass via
# `docker compose build --build-arg GIT_COMMIT=$(git rev-parse --short HEAD)`
# (compose wires GIT_COMMIT from the host env). Default "unknown" is deliberate:
# acceptance refuses an unidentified process rather than testing a stale artifact.
ARG GIT_COMMIT=unknown
ARG APP_VERSION=1.0.0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    GIT_COMMIT=${GIT_COMMIT} \
    APP_VERSION=${APP_VERSION}

# Runtime-only libs: libpq for psycopg, curl for the healthcheck. Create a
# non-root user to run the app.
RUN apk add --no-cache libpq curl \
    && adduser -D -u 10001 appuser

# Bring the resolved virtualenv over from the builder stage.
COPY --from=builder /app/.venv /app/.venv

# Application source (filtered by .dockerignore).
COPY . /app

RUN mkdir -p /app/uploads && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
