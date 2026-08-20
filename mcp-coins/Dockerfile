# ── Stage 1: dependency builder ───────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Install uv binary from official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copy dependency manifests and README for optimal layer caching
COPY README.md pyproject.toml uv.lock* ./

# Install production dependencies into a virtual environment
# --frozen: use exact versions from lock file
# --no-dev: skip development dependencies
# --no-install-project: install only deps, not the project itself yet
RUN uv sync --frozen --no-dev --no-install-project

# Copy source code
COPY src/ src/

# Install the project package itself into the venv
RUN uv sync --frozen --no-dev

# ── Stage 2: runtime (minimal image) ──────────────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL org.opencontainers.image.title="mcp-coins" \
      org.opencontainers.image.description="MCP server for cryptocurrency prices via CoinGecko" \
      org.opencontainers.image.version="0.1.0"

WORKDIR /app

# Copy only the virtual environment and source from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src

# Put the venv on PATH so `python` resolves the installed packages
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app/src" \
    PYTHONUNBUFFERED="1" \
    PYTHONDONTWRITEBYTECODE="1"

# Cloud Run injects PORT env var; default to 8080
ENV PORT=8080
EXPOSE 8080

# Create and use a non-root user for security
RUN useradd --create-home --shell /bin/bash appuser
USER appuser

# Health check — FastMCP responds with 405 on GET /mcp (POST-only endpoint)
# Use a lightweight TCP check instead
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:${PORT}/mcp', timeout=3)" 2>/dev/null || exit 1

CMD ["python", "-m", "mcp_coins.server"]
