# 🔌 mcp-coins — FastMCP Cryptocurrency Server

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastMCP](https://img.shields.io/badge/FastMCP-3.4+-00D26A.svg)](https://github.com/jlowin/fastmcp)
[![CoinGecko API](https://img.shields.io/badge/CoinGecko-REST_API-8DC63F.svg)](https://www.coingecko.com/en/api)
[![Google Cloud Run](https://img.shields.io/badge/Cloud_Run-Production-4285F4.svg)](https://cloud.google.com/run)

> A high-performance Model Context Protocol (MCP) server providing real-time cryptocurrency prices and multi-currency fiat conversions over **Streamable-HTTP transport**.

---

## 📐 Component Architecture

```mermaid
graph LR
    classDef client fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef mcp fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef tools fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#fff;
    classDef ext fill:#1c1917,stroke:#f59e0b,stroke-width:2px,color:#fff;

    Client["🤖 ADK Agent / MCP Client<br/>(StreamableHTTPConnectionParams)"]:::client

    subgraph FastMCPServer["🔌 FastMCP Server (Port 8080 / /mcp)"]
        Router["JSON-RPC 2.0 Router<br/>(Streamable HTTP Transport)"]:::mcp
        
        subgraph Toolset["🛠️ Registered MCP Tools"]
            T1["get_crypto_price"]:::tools
            T2["convert_usd_to_crypto"]:::tools
            T3["convert_crypto_to_fiat"]:::tools
            T4["get_supported_coins_info"]:::tools
        end

        HTTPClient["Async CoinGecko Client<br/>(httpx.AsyncClient)"]:::mcp
    end

    CoinGeckoAPI["🌐 CoinGecko REST API v3<br/>(/simple/price)"]:::ext

    Client -->|POST /mcp (JSON-RPC)| Router
    Router --> T1 & T2 & T3 & T4
    T1 & T2 & T3 --> HTTPClient
    HTTPClient -->|HTTPS (10s timeout + retries)| CoinGeckoAPI
```

---

## 🛠️ MCP Tools Reference

### 1. `get_crypto_price`
Queries current prices and 24-hour percentage variations for one or more coins in multiple fiat/crypto currencies.

- **Parameters**:
  - `coins` (`str | list[str]`): Coin ID(s) (e.g. `"bitcoin"`, `["bitcoin", "ethereum"]`, or `"bitcoin,solana"`).
  - `currencies` (`str | list[str] | None`): Target currencies (supported: `"usd"`, `"mxn"`, `"eur"`, `"btc"`). Defaults to `["usd", "mxn", "eur"]`.
- **Response Schema**:
  ```json
  {
    "prices": {
      "bitcoin": {
        "usd": 69441.0,
        "mxn": 1177676.0,
        "eur": 63890.0,
        "usd_24h_change": 7.94
      }
    },
    "currencies": ["usd", "mxn", "eur"],
    "coins": ["bitcoin"],
    "source": "CoinGecko"
  }
  ```

---

### 2. `convert_usd_to_crypto`
Calculates how much cryptocurrency a specific USD fiat amount buys at the current live exchange rate.

- **Parameters**:
  - `usd_amount` (`float`): Amount in US Dollars (must be positive).
  - `coin` (`str`): Target cryptocurrency ID (defaults to `"bitcoin"`).
- **Response Schema**:
  ```json
  {
    "usd_amount": 100.0,
    "coin": "bitcoin",
    "crypto_amount": 0.00144001,
    "price_per_coin_usd": 69441.0
  }
  ```

---

### 3. `convert_crypto_to_fiat`
Calculates the fiat equivalent of a specified amount of cryptocurrency.

- **Parameters**:
  - `crypto_amount` (`float`): Amount in crypto units (must be positive).
  - `coin` (`str`): Source cryptocurrency ID (defaults to `"bitcoin"`).
  - `currency` (`str`): Target fiat currency (`"usd"`, `"mxn"`, `"eur"`).
- **Response Schema**:
  ```json
  {
    "crypto_amount": 0.5,
    "coin": "bitcoin",
    "currency": "mxn",
    "fiat_value": 588838.0,
    "price_per_coin": 1177676.0
  }
  ```

---

### 4. `get_supported_coins_info`
Returns a catalog of popular coin IDs and supported target currencies for query assistance.

- **Parameters**: None.
- **Response Schema**:
  ```json
  {
    "popular_coins": {
      "Bitcoin": "bitcoin",
      "Ethereum": "ethereum",
      "Solana": "solana",
      "Cardano": "cardano",
      "Ripple": "ripple"
    },
    "supported_currencies": ["usd", "mxn", "eur", "btc"]
  }
  ```

---

## 💻 Local Development

### Installation
```bash
cd mcp-coins
uv sync
```

### Run Locally
```bash
uv run python -m mcp_coins.server
# Server starts listening on http://localhost:8080/mcp
```

### Run Automated Tests
```bash
uv run pytest tests/ -v
uv run ruff check .
```

---

## ☁️ Google Cloud Run Deployment

Deploy via the root automation script:
```bash
./deploy.sh
```

Or deploy directly via `gcloud`:
```bash
gcloud run deploy mcp-coins \
    --source . \
    --region=us-central1 \
    --platform=managed \
    --allow-unauthenticated \
    --port=8080 \
    --memory=512Mi \
    --cpu=1
```

Live production endpoint: `https://mcp-coins-gzedfdcm3q-uc.a.run.app/mcp`
