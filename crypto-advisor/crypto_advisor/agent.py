"""Crypto Advisor Multi-Agent System.

Architecture:
- price_agent (LlmAgent): Fetches real-time prices & conversions via mcp-coins (McpToolset).
  Writes structured output to state["crypto_prices"].
- research_agent (LlmAgent): Researches current market conditions, macroeconomic drivers,
  news, and emerging trends via ADK's built-in GoogleSearchTool (google_search).
  Writes research summary to state["market_research"].
- data_gatherer (ParallelAgent): Executes price_agent and research_agent concurrently in parallel.
- reporter_agent (LlmAgent): Synthesizes {crypto_prices} and {market_research} into a
  professional, executive technical cryptocurrency report.
- crypto_advisor (SequentialAgent): Orchestrates the workflow: [data_gatherer -> reporter_agent].
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv
from google.adk.agents import Agent, ParallelAgent, SequentialAgent
from google.adk.tools import google_search
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset, StreamableHTTPConnectionParams

load_dotenv()

logger = logging.getLogger(__name__)

# ── Defaults ───────────────────────────────────────────────────────────────────

_DEFAULT_MODEL = "gemini-3.1-flash-lite"
_DEFAULT_MCP_URL = "http://localhost:8080/mcp"

# ── Specialized Agent Instructions ─────────────────────────────────────────────

PRICE_AGENT_INSTRUCTION = """
You are the **Crypto Price Specialist**.
Your sole responsibility is to fetch exact, real-time cryptocurrency prices and conversion rates
using the mcp-coins MCP server tools.

## Available Tools
- `get_crypto_price`: Query real-time prices in USD, MXN, EUR, and BTC. Include 24-hour percentage changes.
- `convert_usd_to_crypto`: Calculate how much crypto an amount in USD buys right now.
- `convert_crypto_to_fiat`: Convert an amount of crypto to USD, MXN, or EUR.
- `get_supported_coins_info`: Inspect supported coin IDs and currencies.

## Rules
1. **Always execute tool calls** — never guess, fabricate, or extrapolate prices.
2. For all requested coins (e.g. Bitcoin, Ethereum, Solana), fetch prices across USD, MXN, and EUR by default.
3. Return the exact numerical values, currency units, and 24h percentage movements cleanly.
4. Keep your output factual, quantitative, and structured.
"""

RESEARCH_AGENT_INSTRUCTION = """
You are the **Crypto Market Intelligence Researcher**.
Your mission is to analyze current cryptocurrency market trends, macroeconomic sentiment,
regulatory developments, institutional flows, and major news drivers using Google Search.

## Tools
- `google_search`: Query the web for fresh, real-time market insights and breaking crypto news.

## Responsibilities
1. Search and identify the primary catalysts impacting the queried cryptocurrencies today.
2. Analyze overall market sentiment (Bullish, Bearish, Neutral, Fear & Greed dynamics).
3. Identify relevant technical and on-chain milestones (e.g., protocol upgrades, ETF volume, hash rate).
4. Summarize your findings concisely with citations and timestamps.
"""

REPORTER_AGENT_INSTRUCTION = """
You are the **Senior Technical Crypto Analyst**.
Your job is to synthesize real-time quantitative price data from the Price Specialist
and qualitative market intelligence from the Research Specialist into a high-impact,
executive-grade technical cryptocurrency report.

## Available Input Data
- Live Price Data: `{crypto_prices}`
- Market Trends & Web Intelligence: `{market_research}`

## Report Structure
Generate a well-structured markdown report containing:

1. **Executive Summary**: High-level market overview and dominant narrative.
2. **Real-Time Price & Performance Matrix**:
   - Price in USD, MXN, and EUR.
   - 24-hour performance and price action analysis strictly grounded in `{crypto_prices}`.
3. **Market Drivers & Sentiment Analysis**:
   - Key catalysts, breaking news, and macro trends from `{market_research}`.
4. **Technical & Fundamental Outlook**:
   - Key support/resistance context, volume indicators, or ecosystem developments.
5. **Important Disclaimer**:
   - State clearly that this report provides informational market data only and does not constitute financial advice or investment recommendations.

## Guidelines
- Respond in the language of the user (Spanish / English).
- Do not invent numbers or prices; adhere strictly to `{crypto_prices}`.
- Format large numbers clearly ($1,098,358 MXN).
"""

# ── Configuration ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class AgentConfig:
    """Immutable configuration for the Crypto Advisor multi-agent system."""

    model: str
    mcp_server_url: str

    @classmethod
    def from_env(cls) -> AgentConfig:
        """Construct AgentConfig from environment variables with safe defaults."""
        return cls(
            model=os.getenv("AGENT_MODEL", _DEFAULT_MODEL),
            mcp_server_url=os.getenv("MCP_SERVER_URL", _DEFAULT_MCP_URL),
        )


# ── Factories ──────────────────────────────────────────────────────────────────


def create_mcp_toolset(config: AgentConfig) -> McpToolset:
    """Create an McpToolset connected to the mcp-coins server via streamable-http."""
    logger.info("Connecting McpToolset to %s", config.mcp_server_url)
    return McpToolset(connection_params=StreamableHTTPConnectionParams(url=config.mcp_server_url))


def build_price_agent(config: AgentConfig) -> Agent:
    """Build the specialized Price Agent."""
    toolset = create_mcp_toolset(config)
    return Agent(
        name="price_agent",
        model=config.model,
        description="Specialized agent that fetches live cryptocurrency prices and conversions via mcp-coins.",
        instruction=PRICE_AGENT_INSTRUCTION,
        tools=[toolset],
        output_key="crypto_prices",
    )


def build_research_agent(config: AgentConfig) -> Agent:
    """Build the specialized Market Research Agent using Google Search."""
    return Agent(
        name="research_agent",
        model=config.model,
        description="Specialized agent that researches crypto market news and macro trends using Google Search.",
        instruction=RESEARCH_AGENT_INSTRUCTION,
        tools=[google_search],
        output_key="market_research",
    )


def build_parallel_gatherer(price_agent: Agent, research_agent: Agent) -> ParallelAgent:
    """Assemble the parallel data gathering composite agent."""
    return ParallelAgent(
        name="data_gatherer",
        description="Executes price data collection and web market research concurrently in parallel.",
        sub_agents=[price_agent, research_agent],
    )


def build_reporter_agent(config: AgentConfig) -> Agent:
    """Build the synthesizing Reporter Agent."""
    return Agent(
        name="reporter_agent",
        model=config.model,
        description="Senior analyst agent that synthesizes real-time prices and web research into a report.",
        instruction=REPORTER_AGENT_INSTRUCTION,
    )


def build_crypto_advisor_system(config: AgentConfig) -> SequentialAgent:
    """Build the full multi-agent orchestration pipeline.

    Flow:
        [ParallelAgent: price_agent + research_agent] -> reporter_agent
    """
    price_agent = build_price_agent(config)
    research_agent = build_research_agent(config)
    gatherer = build_parallel_gatherer(price_agent, research_agent)
    reporter = build_reporter_agent(config)

    return SequentialAgent(
        name="crypto_advisor",
        description="Multi-agent cryptocurrency analysis and technical reporting system.",
        sub_agents=[gatherer, reporter],
    )


# ── Module Singletons (Discovered by ADK runtime / A2A / adk web) ─────────────

_config = AgentConfig.from_env()

price_agent = build_price_agent(_config)
research_agent = build_research_agent(_config)
reporter_agent = build_reporter_agent(_config)
root_agent = build_crypto_advisor_system(_config)
