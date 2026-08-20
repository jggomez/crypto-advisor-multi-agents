#!/usr/bin/env bash
# ==============================================================================
# run_local.sh - Run full Crypto Advisor Ecosystem locally:
# 1. mcp-coins FastMCP Server (port 8080)
# 2. crypto-advisor Multi-Agent ADK Backend with FastAPI & Streaming SSE (port 8000)
# 3. Modern Frontend Web UI (served at http://localhost:8000/ and http://localhost:8000/ui)
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MCP_DIR="${ROOT_DIR}/mcp-coins"
ADK_DIR="${ROOT_DIR}/crypto-advisor"
FRONTEND_DIR="${ROOT_DIR}/frontend"

MCP_PORT=8080
API_PORT=8000

# Color codes
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m' # No Color

echo -e "${BOLD}${CYAN}====================================================================${NC}"
echo -e "${BOLD}${CYAN}   🚀 Starting Crypto Advisor Ecosystem (Frontend + Agents + MCP)  ${NC}"
echo -e "${BOLD}${CYAN}====================================================================${NC}"

# Check prerequisites
if ! command -v uv &>/dev/null; then
    echo -e "${RED}[ERROR] 'uv' is not installed or not in PATH.${NC}"
    echo "Please install uv: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
fi

# Ensure .env exists in crypto-advisor
if [ ! -f "${ADK_DIR}/.env" ]; then
    if [ -f "${ADK_DIR}/.env.example" ]; then
        echo -e "${YELLOW}[WARN] '${ADK_DIR}/.env' not found. Creating from .env.example...${NC}"
        cp "${ADK_DIR}/.env.example" "${ADK_DIR}/.env"
    fi
fi

# Free up ports if already in use
free_port() {
    local port="$1"
    local pids
    pids=$(lsof -ti:"${port}" 2>/dev/null || true)
    if [ -n "${pids}" ]; then
        echo -e "${YELLOW}[INFO] Freeing port ${port} (PID: ${pids})...${NC}"
        echo "${pids}" | xargs kill -9 2>/dev/null || true
        sleep 1
    fi
}

free_port "${MCP_PORT}"
free_port "${API_PORT}"

# Process tracking and clean shutdown
MCP_PID=""
API_PID=""

cleanup() {
    echo -e "\n${YELLOW}[INFO] Stopping all ecosystem services...${NC}"
    if [ -n "${API_PID}" ] && kill -0 "${API_PID}" 2>/dev/null; then
        kill "${API_PID}" 2>/dev/null || true
    fi
    if [ -n "${MCP_PID}" ] && kill -0 "${MCP_PID}" 2>/dev/null; then
        kill "${MCP_PID}" 2>/dev/null || true
    fi
    free_port "${MCP_PORT}"
    free_port "${API_PORT}"
    echo -e "${GREEN}[OK] All services stopped cleanly.${NC}"
}

trap cleanup SIGINT SIGTERM EXIT

# ── 1. Start FastMCP Server (mcp-coins) ─────────────────────────────────────────
echo -e "\n${BOLD}[1/2] 🔌 Launching mcp-coins FastMCP server on port ${MCP_PORT}...${NC}"
cd "${MCP_DIR}"
uv run mcp-coins &
MCP_PID=$!

# Wait for MCP server to start listening
echo -n "Waiting for MCP server on port ${MCP_PORT}..."
MAX_RETRIES=20
COUNT=0
until lsof -i:"${MCP_PORT}" >/dev/null 2>&1 || [ $COUNT -eq $MAX_RETRIES ]; do
    echo -n "."
    sleep 0.5
    COUNT=$((COUNT + 1))
done
echo ""

if [ $COUNT -eq $MAX_RETRIES ]; then
    echo -e "${RED}[ERROR] mcp-coins failed to start on port ${MCP_PORT}.${NC}"
    exit 1
fi
echo -e "${GREEN}[OK] mcp-coins is live at http://localhost:${MCP_PORT}/mcp${NC}"

# ── 2. Start FastAPI Backend & Frontend UI (crypto-advisor) ────────────────────
echo -e "\n${BOLD}[2/2] 🤖 Launching Multi-Agent FastAPI Backend & Frontend UI on port ${API_PORT}...${NC}"
cd "${ADK_DIR}"
uv run uvicorn crypto_advisor.api:app --host 0.0.0.0 --port "${API_PORT}" &
API_PID=$!

# Wait for FastAPI server to start listening
echo -n "Waiting for FastAPI & Frontend on port ${API_PORT}..."
COUNT=0
until lsof -i:"${API_PORT}" >/dev/null 2>&1 || [ $COUNT -eq $MAX_RETRIES ]; do
    echo -n "."
    sleep 0.5
    COUNT=$((COUNT + 1))
done
echo ""

if [ $COUNT -eq $MAX_RETRIES ]; then
    echo -e "${RED}[ERROR] FastAPI server failed to start on port ${API_PORT}.${NC}"
    exit 1
fi

echo -e "\n${BOLD}${GREEN}====================================================================${NC}"
echo -e "${BOLD}${GREEN}   ✓ All services are up and running!                              ${NC}"
echo -e "${BOLD}${GREEN}====================================================================${NC}"
echo -e "• ${BOLD}🌐 Web Frontend (UI):${NC}    ${CYAN}http://localhost:${API_PORT}/${NC} (or http://localhost:${API_PORT}/ui)"
echo -e "• ${BOLD}⚡ SSE Streaming API:${NC}    ${CYAN}POST http://localhost:${API_PORT}/api/chat/stream${NC}"
echo -e "• ${BOLD}📄 FastAPI Swagger/Docs:${NC} ${CYAN}http://localhost:${API_PORT}/docs${NC}"
echo -e "• ${BOLD}🔌 FastMCP Server:${NC}       ${CYAN}http://localhost:${MCP_PORT}/mcp${NC}"
echo -e "\n${BOLD}Ecosistema multi-agente:${NC}"
echo -e "  └─ [ParallelAgent] price_agent (mcp-coins) + research_agent (Google Search)"
echo -e "  └─ [Sequential]    reporter_agent (Síntesis técnica)"
echo -e "\n${YELLOW}Presiona Ctrl+C para detener todos los servidores.${NC}\n"

# Open browser if on macOS
if command -v open &>/dev/null; then
    echo -e "${CYAN}[INFO] Opening Web UI in browser: http://localhost:${API_PORT}/${NC}"
    open "http://localhost:${API_PORT}/" 2>/dev/null || true
fi

# Keep script running and wait for child processes
wait "${API_PID}" "${MCP_PID}"
