#!/usr/bin/env bash
# ==============================================================================
# deploy.sh - Automated Cloud Run Deployment for Crypto Agents Ecosystem
#
# Steps:
# 1. Deploys FastMCP server (mcp-coins) to Google Cloud Run
# 2. Obtains mcp-coins Cloud Run URL
# 3. Deploys crypto-advisor Multi-Agent ADK service to Cloud Run with MCP_SERVER_URL
# 4. Updates frontend/config.js with the live Cloud Run agent endpoint
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MCP_DIR="${ROOT_DIR}/mcp-coins"
ADK_DIR="${ROOT_DIR}/crypto-advisor"
FRONTEND_DIR="${ROOT_DIR}/frontend"

# Colors
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BOLD}${CYAN}====================================================================${NC}"
echo -e "${BOLD}${CYAN}   🚀 Deploying Crypto Agents Ecosystem to Google Cloud Run        ${NC}"
echo -e "${BOLD}${CYAN}====================================================================${NC}"

# Check prerequisites
if ! command -v gcloud &>/dev/null; then
    echo -e "${RED}[ERROR] 'gcloud' CLI is not installed or not in PATH.${NC}"
    exit 1
fi

PROJECT_ID=$(gcloud config get-value project 2>/dev/null || echo "")
if [ -z "${PROJECT_ID}" ] || [ "${PROJECT_ID}" = "(unset)" ]; then
    PROJECT_ID="devhack-3f0c2"
fi

REGION=$(gcloud config get-value compute/region 2>/dev/null || echo "")
if [ -z "${REGION}" ] || [ "${REGION}" = "(unset)" ]; then
    REGION="us-central1"
fi

echo -e "• ${BOLD}Project ID:${NC} ${GREEN}${PROJECT_ID}${NC}"
echo -e "• ${BOLD}Region:${NC}     ${GREEN}${REGION}${NC}"

# ── Step 1: Enable required GCP APIs & IAM permissions ────────────────────────
echo -e "\n${BOLD}[1/4] 🔧 Enabling GCP Services and IAM permissions...${NC}"
gcloud services enable \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com \
    aiplatform.googleapis.com \
    --project="${PROJECT_ID}" --quiet || true

PROJECT_NUMBER=$(gcloud projects describe "${PROJECT_ID}" --format="value(projectNumber)" 2>/dev/null || echo "")
if [ -n "${PROJECT_NUMBER}" ]; then
    gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
        --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
        --role="roles/aiplatform.user" --quiet 2>/dev/null || true
fi

# ── Step 2: Deploy mcp-coins FastMCP Server to Cloud Run ──────────────────────
echo -e "\n${BOLD}[2/4] 🔌 Building & Deploying mcp-coins to Cloud Run...${NC}"
cd "${MCP_DIR}"

gcloud run deploy mcp-coins \
    --source . \
    --region="${REGION}" \
    --platform=managed \
    --allow-unauthenticated \
    --port=8080 \
    --memory=512Mi \
    --cpu=1 \
    --min-instances=0 \
    --max-instances=5 \
    --set-env-vars=PYTHONUNBUFFERED=1 \
    --project="${PROJECT_ID}" \
    --quiet

MCP_SERVICE_URL=$(gcloud run services describe mcp-coins --region="${REGION}" --project="${PROJECT_ID}" --format="value(status.url)")
MCP_ENDPOINT="${MCP_SERVICE_URL}/mcp"

echo -e "${GREEN}[OK] mcp-coins deployed successfully:${NC} ${CYAN}${MCP_ENDPOINT}${NC}"

# ── Step 3: Deploy crypto-advisor Multi-Agent Service to Cloud Run ─────────────
echo -e "\n${BOLD}[3/4] 🤖 Building & Deploying crypto-advisor to Cloud Run...${NC}"
cd "${ADK_DIR}"

gcloud run deploy crypto-advisor \
    --source . \
    --region="${REGION}" \
    --platform=managed \
    --allow-unauthenticated \
    --port=8000 \
    --memory=1Gi \
    --cpu=1 \
    --min-instances=0 \
    --max-instances=5 \
    --timeout=300 \
    --set-env-vars=GOOGLE_GENAI_USE_VERTEXAI=true,GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_LOCATION=global,AGENT_MODEL=gemini-3.1-flash-lite,MCP_SERVER_URL=${MCP_ENDPOINT} \
    --project="${PROJECT_ID}" \
    --quiet

AGENT_SERVICE_URL=$(gcloud run services describe crypto-advisor --region="${REGION}" --project="${PROJECT_ID}" --format="value(status.url)")

echo -e "${GREEN}[OK] crypto-advisor deployed successfully:${NC} ${CYAN}${AGENT_SERVICE_URL}${NC}"

# ── Step 4: Configure Local Frontend to use Cloud Run Agent ───────────────────
echo -e "\n${BOLD}[4/4] 🌐 Configuring Local Frontend with Cloud Run API URL...${NC}"

cat <<EOF > "${FRONTEND_DIR}/config.js"
/**
 * CryptoAdvisor AI — Runtime Configuration
 * Automatically updated by deploy.sh
 */
window.CRYPTO_ADVISOR_CONFIG = {
  cloudApiUrl: "${AGENT_SERVICE_URL}",
  defaultMode: "cloud"
};
EOF

echo -e "${GREEN}[OK] '${FRONTEND_DIR}/config.js' updated to point to Cloud Run.${NC}"

# ── Deployment Summary ────────────────────────────────────────────────────────
echo -e "\n${BOLD}${GREEN}====================================================================${NC}"
echo -e "${BOLD}${GREEN}   🎉 Deployment to Google Cloud Run Completed Successfully!       ${NC}"
echo -e "${BOLD}${GREEN}====================================================================${NC}"
echo -e "• ${BOLD}Crypto Advisor Agent (Cloud Run):${NC} ${CYAN}${AGENT_SERVICE_URL}${NC}"
echo -e "• ${BOLD}FastMCP Server (Cloud Run):${NC}       ${CYAN}${MCP_ENDPOINT}${NC}"
echo -e "• ${BOLD}Swagger / OpenAPI Docs:${NC}           ${CYAN}${AGENT_SERVICE_URL}/docs${NC}"
echo -e "• ${BOLD}SSE Streaming Endpoint:${NC}           ${CYAN}${AGENT_SERVICE_URL}/api/chat/stream${NC}"
echo ""
echo -e "${BOLD}Para usar el Frontend local conectado directamente a la nube:${NC}"
echo -e "  1. Ejecuta: ${CYAN}./run_local.sh${NC} o abre ${CYAN}frontend/index.html${NC}"
echo -e "  2. El frontend ya está configurado en modo ${BOLD}'Cloud Run'${NC} apuntando a ${CYAN}${AGENT_SERVICE_URL}${NC}"
echo ""
