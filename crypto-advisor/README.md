# 🤖 crypto-advisor — Multi-Agent Cryptocurrency Intelligence

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Google ADK 2.x](https://img.shields.io/badge/Google_ADK-2.x-4285F4.svg)](https://adk.dev/)
[![Gemini 3.1 Flash Lite](https://img.shields.io/badge/Model-Gemini_3.1_Flash_Lite-7C3AED.svg)](https://cloud.google.com/vertex-ai)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.134+-009688.svg)](https://fastapi.tiangolo.com/)
[![A2A Protocol](https://img.shields.io/badge/Protocol-Agent2Agent_(A2A)-FF6F00.svg)](https://adk.dev/a2a/)

> An autonomous multi-agent intelligence system built on **Google Agent Development Kit (ADK 2.x)**, **Gemini 3.1 Flash Lite (Vertex AI)**, **FastMCP**, and **Google Search**.

---

## 🏛 Multi-Agent Topology & Dataflow

```mermaid
graph TD
    classDef client fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef orch fill:#0f172a,stroke:#6366f1,stroke-width:2px,color:#fff;
    classDef parallel fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef subagent fill:#022c22,stroke:#10b981,stroke-width:2px,color:#fff;
    classDef tools fill:#1c1917,stroke:#f59e0b,stroke-width:2px,color:#fff;
    classDef out fill:#311042,stroke:#ec4899,stroke-width:2px,color:#fff;

    Client["Frontend UI / A2A Peer Agents"]:::client -->|POST /api/chat/stream| Root["SequentialAgent: crypto_advisor"]:::orch

    subgraph Step1["Step 1: Concurrent Intelligence Gathering"]
        Gatherer["ParallelAgent: data_gatherer"]:::parallel
        
        PriceAgent["price_agent<br/>(Gemini 3.1 Flash Lite)"]:::subagent
        ResearchAgent["research_agent<br/>(Gemini 3.1 Flash Lite)"]:::subagent

        MCPToolset["McpToolset<br/>(Streamable HTTP)"]:::tools
        GSearchTool["google_search<br/>(ADK Native Tool)"]:::tools

        Gatherer -->|Spawn Thread 1| PriceAgent
        Gatherer -->|Spawn Thread 2| ResearchAgent

        PriceAgent -->|tools/call| MCPToolset
        ResearchAgent -->|search| GSearchTool

        PriceAgent -->|Write State| StatePrice["state['crypto_prices']"]:::tools
        ResearchAgent -->|Write State| StateResearch["state['market_research']"]:::tools
    end

    subgraph Step2["Step 2: Synthesis & Reporting"]
        ReporterAgent["reporter_agent<br/>(Gemini 3.1 Flash Lite)"]:::subagent
        OutputReport["Technical Market Report<br/>(Prices + Trends + Disclaimer)"]:::out
    end

    Root --> Step1
    StatePrice & StateResearch --> ReporterAgent
    Root --> Step2
    ReporterAgent --> OutputReport
    OutputReport -->|SSE Event Stream| Client
```

---

## 🤖 Specialized Sub-Agents

| Agent | Type | Primary Mission | Tools | Output Key |
| :--- | :--- | :--- | :--- | :--- |
| **`price_agent`** | `LlmAgent` | Fetches exact live prices, 24h % movements, and fiat conversions in USD, MXN, and EUR. | `McpToolset` (`mcp-coins`) | `state["crypto_prices"]` |
| **`research_agent`** | `LlmAgent` | Conducts real-time market sentiment analysis, macroeconomic catalysts, and breaking news. | `google_search` | `state["market_research"]` |
| **`data_gatherer`** | `ParallelAgent` | Concurrent supervisor orchestrating `price_agent` and `research_agent` in parallel. | — | Aggregated State |
| **`reporter_agent`** | `LlmAgent` | Synthesizes quantitative prices and qualitative insights into an executive report with a mandatory legal disclaimer. | — | Final Markdown Report |
| **`crypto_advisor`** | `SequentialAgent` | Root orchestrator: `[data_gatherer ➔ reporter_agent]`. | — | Streaming Output |

---

## 🌐 FastAPI & Server-Sent Events (SSE)

The application [`crypto_advisor/api.py`](file:///Users/jggomez/Documents/devhack/agents-coins/crypto-advisor/crypto_advisor/api.py) combines native ADK capabilities with frontend-optimized streaming:

| Endpoint | Method | Response Format | Purpose |
| :--- | :--- | :--- | :--- |
| **`/api/chat/stream`** | `POST` | `text/event-stream` (SSE) | **Frontend Streaming**: Yields real-time events and markdown chunks. |
| **`/api/chat`** | `POST` | `application/json` | Synchronous execution returning the final synthesized report. |
| **`/.well-known/agent-card.json`** | `GET` | `application/json` | A2A Discovery AgentCard specification. |
| **`/health`** | `GET` | `application/json` | Health check probe (`{"status":"ok"}`). |
| **`/docs`** | `GET` | `text/html` | Swagger UI documentation. |
| **`/` and `/ui`** | `GET` | `text/html` | Serves the modern Web UI. |

---

## ⚖️ Evaluation & Quality Flywheel

The evaluation framework [`tests/eval/eval_config.yaml`](file:///Users/jggomez/Documents/devhack/agents-coins/crypto-advisor/tests/eval/eval_config.yaml) and [`scripts/run_evals.py`](file:///Users/jggomez/Documents/devhack/agents-coins/crypto-advisor/scripts/run_evals.py) validate agent behavior against live execution traces:

```mermaid
graph LR
    classDef eval fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef judge fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef result fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#fff;

    Dataset["Evaluation Dataset<br/>(tests/eval/datasets/)"]:::eval --> Runner["Eval Runner Script<br/>(scripts/run_evals.py)"]:::eval
    Runner --> AgentExecution["Live Multi-Agent Execution<br/>(FastMCP + Search + Vertex AI)"]:::eval
    
    AgentExecution --> Traces["Traces Collector<br/>(eval_traces.json)"]:::eval

    Traces --> M1["no_hallucination_metric<br/>(LLM-as-a-Judge)"]:::judge
    Traces --> M2["proper_tool_use_metric<br/>(LLM-as-a-Judge)"]:::judge
    Traces --> M3["verbosity_and_conciseness_metric<br/>(Python Rule Validator)"]:::judge

    M1 & M2 & M3 --> FinalScore["Evaluation Scoreboard<br/>(1.0 / 1.0 Passed)"]:::result
```

To run the evaluation suite:
```bash
cd crypto-advisor
uv run python scripts/run_evals.py
```

---

## 💻 Local Development & Testing

### Installation & Environment Setup
```bash
cd crypto-advisor
cp .env.example .env
uv sync
```

### Run Server Locally
```bash
uv run uvicorn crypto_advisor.api:app --host 0.0.0.0 --port 8000 --reload
```

### Run Automated Tests
```bash
uv run pytest tests/ -v
uv run ruff check .
```

---

## ☁️ Google Cloud Run Deployment

Deploy the agent to production:
```bash
# From project root
./deploy.sh
```

Live Cloud Run endpoint: `https://crypto-advisor-gzedfdcm3q-uc.a.run.app`
