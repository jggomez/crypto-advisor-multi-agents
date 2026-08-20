# ── Stage 1: Dependency builder ───────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Install uv binary from official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copy dependency manifests and README for optimal layer caching
COPY README.md pyproject.toml uv.lock* ./

# Install production dependencies into a virtual environment
RUN uv sync --frozen --no-dev --no-install-project

# Copy application source code
COPY crypto_advisor/ crypto_advisor/

# Install the project package into the venv
RUN uv sync --frozen --no-dev

# ── Stage 2: Runtime image ───────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="crypto-advisor" \
      org.opencontainers.image.description="Multi-Agent Cryptocurrency Intelligence System with ADK & FastAPI" \
      org.opencontainers.image.version="0.1.0"

WORKDIR /app

# Copy virtual environment and source code
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/crypto_advisor /app/crypto_advisor

# Environment settings
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app" \
    PYTHONUNBUFFERED="1" \
    PYTHONDONTWRITEBYTECODE="1" \
    PORT=8000

EXPOSE 8000

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:' + str(__import__('os').environ.get('PORT', '8000')) + '/health', timeout=3)" 2>/dev/null || exit 1

# Start FastAPI application via Uvicorn (Cloud Run dynamic $PORT binding)
CMD ["sh", "-c", "uvicorn crypto_advisor.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
