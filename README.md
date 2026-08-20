# 🦅 Crypto Agents Ecosystem

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Google ADK](https://img.shields.io/badge/Google_ADK-2.x-4285F4.svg)](https://adk.dev/)
[![FastMCP](https://img.shields.io/badge/FastMCP-3.4+-00D26A.svg)](https://github.com/jlowin/fastmcp)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.134+-009688.svg)](https://fastapi.tiangolo.com/)
[![Google Cloud Run](https://img.shields.io/badge/Google_Cloud_Run-Production-4285F4.svg)](https://cloud.google.com/run)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> An enterprise-grade, multi-agent cryptocurrency intelligence platform powered by **Google Agent Development Kit (ADK 2.x)**, **Gemini 3.1 Flash Lite**, **FastMCP**, and **Vertex AI**.

---

## 🖥️ Web User Interface Preview

![CryptoAdvisor AI Web Application Preview](screenshots/img1.png)

---

## 📐 System Architecture

```mermaid
graph TD
    classDef client fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef backend fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#fff;
    classDef agent fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef tool fill:#1c1917,stroke:#f59e0b,stroke-width:2px,color:#fff;
    classDef cloud fill:#022c22,stroke:#06b6d4,stroke-width:2px,color:#fff;

    subgraph ClientLayer["🖥️ Client Layer"]
        UI["Modern Web UI<br/>(Tailwind CSS + Vanilla JS)"]:::client
        A2AClient["External A2A Agents / Services"]:::client
    end

    subgraph FastAPILayer["⚡ FastAPI Gateway & Runner (Port 8000)"]
        StreamAPI["POST /api/chat/stream<br/>(Server-Sent Events)"]:::backend
        SyncAPI["POST /api/chat"]:::backend
        A2AEndpoint["A2A Protocol Layer<br/>(/.well-known/agent-card.json)"]:::backend
        StaticFiles["Static UI Server (/ and /ui)"]:::backend
    end

    subgraph ADKMultiAgent["🤖 ADK Multi-Agent Orchestration (crypto-advisor)"]
        Advisor["crypto_advisor<br/>(SequentialAgent)"]:::agent
        Gatherer["data_gatherer<br/>(ParallelAgent)"]:::agent
        PriceAgent["price_agent<br/>(LlmAgent)"]:::agent
        ResearchAgent["research_agent<br/>(LlmAgent)"]:::agent
        ReporterAgent["reporter_agent<br/>(LlmAgent)"]:::agent
    end

    subgraph ToolsAndServices["🔌 Tools & External Services"]
        MCPServer["mcp-coins FastMCP Server<br/>(Streamable HTTP: Port 8080)"]:::tool
        CoinGecko["CoinGecko REST API"]:::cloud
        GoogleSearch["ADK Google Search Tool"]:::cloud
        Gemini["Vertex AI: Gemini 3.1 Flash Lite"]:::cloud
    end

    UI -->|SSE Stream / Fetch| StreamAPI
    UI -->|Static Assets| StaticFiles
    A2AClient -->|A2A Protocol| A2AEndpoint

    StreamAPI --> Advisor
    SyncAPI --> Advisor

    Advisor -->|Step 1: Concurrent Gathering| Gatherer
    Gatherer -->|Parallel Branch A| PriceAgent
    Gatherer -->|Parallel Branch B| ResearchAgent

    PriceAgent -->|McpToolset| MCPServer
    MCPServer -->|HTTPS REST| CoinGecko

    ResearchAgent -->|Web Search| GoogleSearch
    
    PriceAgent -.->|Llm Inference| Gemini
    ResearchAgent -.->|Llm Inference| Gemini
    ReporterAgent -.->|Llm Inference| Gemini

    Gatherer -->|State: crypto_prices & market_research| ReporterAgent
    Advisor -->|Step 2: Synthesis & Reporting| ReporterAgent
    ReporterAgent -->|Structured Report + Disclaimer| StreamAPI
```

---

## 🚀 Live Cloud Run Endpoints

| Service | Protocol | Live Public Endpoint |
| :--- | :--- | :--- |
| **`crypto-advisor`** | FastAPI / SSE / Multi-Agent ADK | `https://crypto-advisor-gzedfdcm3q-uc.a.run.app` |
| **`mcp-coins`** | FastMCP (`streamable-http`) | `https://mcp-coins-gzedfdcm3q-uc.a.run.app/mcp` |
| **OpenAPI Docs** | Swagger UI | `https://crypto-advisor-gzedfdcm3q-uc.a.run.app/docs` |
| **SSE Streaming** | Server-Sent Events Chat Stream | `POST https://crypto-advisor-gzedfdcm3q-uc.a.run.app/api/chat/stream` |

---

## 🗂️ Project Repository Structure

```
agents-coins/
├── crypto-advisor/             # Multi-agent system (ADK 2.x, FastAPI, A2A, Evals)
│   ├── crypto_advisor/
│   │   ├── agent.py            # Multi-agent graph (Price, Research, Reporter, Advisor)
│   │   ├── api.py              # FastAPI application, SSE streaming, static file routes
│   │   ├── a2a.py              # Agent-to-Agent (A2A) protocol adapter & AgentCard
│   │   └── __init__.py         # Package exports
│   ├── tests/                  # Unit & integration test suite (39 tests)
│   │   ├── test_agent.py       # Agent contract & prompt tests
│   │   ├── test_api.py         # FastAPI endpoints & CORS tests
│   │   ├── test_a2a.py         # A2A protocol integration tests
│   │   ├── test_integration.py # E2E frontend static assets & pipeline tests
│   │   └── test_eval_metrics.py# Evals & schema verification
│   ├── scripts/
│   │   └── run_evals.py        # Live evaluation runner with LLM-as-judge
│   ├── artifacts/traces/       # Live evaluation execution traces
│   ├── Dockerfile              # Multi-stage production container
│   ├── cloudbuild.yaml         # Cloud Build CI/CD pipeline
│   └── README.md               # crypto-advisor specialized technical guide
│
├── mcp-coins/                  # FastMCP cryptocurrency server
│   ├── src/mcp_coins/
│   │   ├── server.py           # FastMCP server factory & runner
│   │   ├── tools.py            # FastMCP tools (get_crypto_price, conversions, catalog)
│   │   ├── coingecko.py        # Async CoinGecko REST client with error handling
│   │   └── __init__.py         # Package exports
│   ├── tests/                  # Unit tests (23 tests)
│   │   ├── test_server.py      # MCP server factory & registration tests
│   │   └── test_tools.py       # Tools input normalization & math tests
│   ├── Dockerfile              # Multi-stage production container
│   ├── cloudbuild.yaml         # Cloud Build CI/CD pipeline
│   └── README.md               # mcp-coins specialized technical guide
│
├── frontend/                   # Modern Web UI (Tailwind CSS, Vanilla JS)
│   ├── index.html              # Responsive FinTech Dark UI layout
│   ├── styles.css              # Custom styling, markdown tables, badges
│   ├── app.js                  # SSE consumer, agent stepper, markdown renderer
│   ├── config.js               # Dynamic backend configuration (Local vs Cloud Run)
│   └── README.md               # Frontend technical guide
│
├── run_local.sh                # Single-command local environment runner
├── deploy.sh                   # Automated Google Cloud Run deployment script
├── mcp_config.json             # Root MCP server configuration
└── README.md                   # Ecosystem root documentation
```

---

## ⚡ Execution Flow (Sequence Diagram)

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 User / Browser
    participant API as ⚡ FastAPI (/api/chat/stream)
    participant Advisor as 🤖 crypto_advisor (Sequential)
    participant Gatherer as 🔀 data_gatherer (Parallel)
    participant Price as 💰 price_agent
    participant MCP as 🔌 mcp-coins (FastMCP)
    participant Research as 🔍 research_agent
    participant Google as 🌐 Google Search
    participant Reporter as 📊 reporter_agent

    User->>API: POST /api/chat/stream {"message": "Bitcoin & Ethereum status"}
    API->>Advisor: runner.run_async()
    
    Advisor->>Gatherer: Execute Parallel Gathering
    par Fetch Prices
        Gatherer->>Price: Invoke price_agent
        Price->>MCP: Call get_crypto_price(['bitcoin', 'ethereum'], ['usd', 'mxn', 'eur'])
        MCP-->>Price: {prices: {bitcoin: {...}, ethereum: {...}}}
        Price-->>Gatherer: Write to state["crypto_prices"]
    and Web Market Research
        Gatherer->>Research: Invoke research_agent
        Research->>Google: Call google_search("Bitcoin Ethereum news catalysts 2026")
        Google-->>Research: Web snippets & macroeconomic trends
        Research-->>Gatherer: Write to state["market_research"]
    end
    Gatherer-->>Advisor: Parallel State Ready

    Advisor->>Reporter: Invoke reporter_agent(crypto_prices, market_research)
    Reporter->>Reporter: Synthesize Executive Summary, Price Matrix, Outlook & Disclaimer
    Reporter-->>API: Stream chunks & events (text/event-stream)
    API-->>User: Live SSE events (Agent status badges + Markdown chunks)
    API-->>User: data: [DONE]
```

---

## 🛠️ Quick Start

### Prerequisites
- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) (Ultra-fast Python package manager)
- Google Cloud SDK (`gcloud`) authenticated with Vertex AI access

### 1. Run Everything Locally
Execute the unified local launcher:
```bash
./run_local.sh
```
This automatically:
1. Starts `mcp-coins` FastMCP server on `http://localhost:8080/mcp`.
2. Starts `crypto-advisor` FastAPI backend on `http://localhost:8000`.
3. Opens the Web UI in your default browser at `http://localhost:8000/`.

---

### 2. Deploy to Google Cloud Run
Deploy both containers to production and configure the local frontend with one command:
```bash
./deploy.sh
```
This automatically:
1. Enables required GCP APIs and binds IAM roles (`roles/aiplatform.user`).
2. Builds and deploys `mcp-coins` to Cloud Run.
3. Deploys `crypto-advisor` configured with Vertex AI and the live Cloud Run MCP URL.
4. Updates `frontend/config.js` to point to the live Cloud Run endpoint.

---

## 🧪 Testing and Quality Verification

Run the entire test suite across all sub-projects:

```bash
# Test mcp-coins (23 unit tests)
cd mcp-coins && uv run pytest tests/ -v && uv run ruff check .

# Test crypto-advisor (39 unit & integration tests)
cd ../crypto-advisor && uv run pytest tests/ -v && uv run ruff check .
```

**Total: 62 automated tests passing with 100% success rate (`exit code 0`).**

---

## ⚖️ Evaluation & Quality Flywheel

The multi-agent system includes an LLM-as-a-judge evaluation suite in `crypto-advisor/scripts/run_evals.py` verifying:
- **`no_hallucination_metric`**: LLM judge validating that all numbers strictly match tool outputs.
- **`proper_tool_use_metric`**: LLM judge confirming the proper invocation of FastMCP and Google Search tools.
- **`verbosity_and_conciseness_metric`**: Deterministic length and formatting validator.

To run live evaluations:
```bash
cd crypto-advisor
uv run python scripts/run_evals.py
```
Live traces are stored in `crypto-advisor/artifacts/traces/eval_traces.json`.

---

## 📄 License
This project is licensed under the MIT License.
