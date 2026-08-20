# 🌐 CryptoAdvisor AI — Web Frontend

[![HTML5](https://img.shields.io/badge/HTML5-E34F26.svg)](https://developer.mozilla.org/en-US/docs/Web/HTML)
[![Tailwind CSS 3.x](https://img.shields.io/badge/Tailwind_CSS-3.x-38B2AC.svg)](https://tailwindcss.com/)
[![Vanilla JS](https://img.shields.io/badge/JavaScript-ES6+-F7DF1E.svg)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![SSE Streaming](https://img.shields.io/badge/SSE-Server--Sent_Events-00D26A.svg)](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events)

> A modern, responsive FinTech Dark Theme web interface designed for real-time interaction with the **CryptoAdvisor AI** multi-agent backend.

---

## 🖥️ User Interface Preview

![CryptoAdvisor AI Web Frontend](../screenshots/img1.png)

---

## 🎨 UI Architecture & Features

```mermaid
graph TD
    classDef ui fill:#1e293b,stroke:#3b82f6,stroke-width:2px,color:#fff;
    classDef stream fill:#1e1b4b,stroke:#8b5cf6,stroke-width:2px,color:#fff;
    classDef render fill:#0f172a,stroke:#10b981,stroke-width:2px,color:#fff;
    classDef backend fill:#1c1917,stroke:#f59e0b,stroke-width:2px,color:#fff;

    subgraph UIComponents["🖥️ Frontend UI Components (index.html & styles.css)"]
        Navbar["Top Navbar & Backend Switcher<br/>(Local vs Cloud Run)"]:::ui
        WelcomeView["Welcome Screen & Quick Action Prompts"]:::ui
        ChatScroll["Chat Scroll Container & History"]:::ui
        AgentStepper["Live Multi-Agent Progress Badges"]:::ui
        ActionButtons["Copy Report & Download .md Actions"]:::ui
    end

    subgraph StreamingEngine["⚡ Reactive Streaming Engine (app.js)"]
        FetchCall["fetch(POST /api/chat/stream)"]:::stream
        StreamReader["ReadableStream & TextDecoder"]:::stream
        EventParser["SSE Line Parser ('data: {...}')"]:::stream
        StateTracker["Agent State Displayer"]:::stream
    end

    subgraph RenderEngine["📝 Markdown & Sanitization"]
        MarkedParser["marked.js (GFM Tables & Formats)"]:::render
        DOMPurifySanitizer["DOMPurify (XSS Protection)"]:::render
    end

    subgraph BackendEndpoints["☁️ Backend Gateways"]
        LocalEndpoint["Local FastAPI (http://localhost:8000)"]:::backend
        CloudRunEndpoint["Cloud Run (https://crypto-advisor-...run.app)"]:::backend
    end

    Navbar -->|Select Active Target| FetchCall
    FetchCall --> LocalEndpoint
    FetchCall --> CloudRunEndpoint

    FetchCall --> StreamReader
    StreamReader --> EventParser
    EventParser -->|Extract Agent Authors| StateTracker
    StateTracker --> AgentStepper
    EventParser -->|Extract Markdown Delta| MarkedParser
    MarkedParser --> DOMPurifySanitizer
    DOMPurifySanitizer --> ChatScroll
    ChatScroll --> ActionButtons
```

---

## 🚀 Key Features

1. **⚡ Server-Sent Events (SSE) Streaming**:
   - Consumes `text/event-stream` chunks natively without third-party heavy frameworks.
   - Smooth token-by-token and block-by-block text streaming.

2. **🤖 Live Multi-Agent Step Tracker**:
   - Visual progress badges that update dynamically as sub-agents execute:
     - `🔀 Parallel Data Gathering` (Active)
     - `💰 Price Specialist (mcp-coins)` (Live tool call)
     - `🔍 Market Researcher (Google Search)` (Live search)
     - `📊 Senior Analyst (Reporter)` (Report synthesis)

3. **🔄 Instant Local vs. Cloud Run Switcher**:
   - Switch between local development (`http://localhost:8000`) and deployed Cloud Run (`https://crypto-advisor-gzedfdcm3q-uc.a.run.app`) with one click in the top navbar.
   - Persisted across reloads via `localStorage` and configured through [`frontend/config.js`](file:///Users/jggomez/Documents/devhack/agents-coins/frontend/config.js).

4. **📊 Financial Markdown Tables & Formatting**:
   - Styled cryptocurrency comparison tables with USD, MXN, and EUR values.
   - Syntax-highlighted callout boxes for disclaimers and catalysts.
   - One-click **Copy to Clipboard** and **Download Markdown Report** buttons.

---

## 🗂️ Directory Structure

```
frontend/
├── index.html       # HTML5 Semantic layout with Tailwind CSS CDN
├── styles.css       # Custom FinTech Dark styles, scrollbars, and tables
├── app.js           # Vanilla ES6+ client logic, SSE reader, and state tracker
├── config.js        # Runtime endpoint configuration (auto-updated by deploy.sh)
└── README.md        # Frontend documentation
```

---

## 💻 How to Run

### Option 1: Standalone Browser Launch
Open [`frontend/index.html`](file:///Users/jggomez/Documents/devhack/agents-coins/frontend/index.html) directly in any modern browser (Chrome, Firefox, Safari, Edge). It will connect to the Cloud Run agent automatically!

### Option 2: Served via FastAPI / Local Launcher
```bash
./run_local.sh
```
Access the application at [http://localhost:8000/](http://localhost:8000/) or [http://localhost:8000/ui](http://localhost:8000/ui).
