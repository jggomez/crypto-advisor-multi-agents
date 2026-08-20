"""Crypto Advisor Multi-Agent Package.

ADK discovers root_agent from this module automatically.

Exported primitives:
- app: FastAPI application with SSE streaming and CORS
- root_agent: Full Sequential multi-agent pipeline (data_gatherer -> reporter_agent)
- price_agent: Real-time crypto price and conversion agent (mcp-coins)
- research_agent: Live market research and trend agent (Google Search)
- reporter_agent: Technical synthesis and reporting agent
"""

from .a2a import create_a2a_app, get_agent_card_info
from .agent import (
    AgentConfig,
    build_crypto_advisor_system,
    build_parallel_gatherer,
    build_price_agent,
    build_reporter_agent,
    build_research_agent,
    price_agent,
    reporter_agent,
    research_agent,
    root_agent,
)
from .api import app

__all__ = [
    "AgentConfig",
    "app",
    "build_crypto_advisor_system",
    "build_parallel_gatherer",
    "build_price_agent",
    "build_reporter_agent",
    "build_research_agent",
    "create_a2a_app",
    "get_agent_card_info",
    "price_agent",
    "reporter_agent",
    "research_agent",
    "root_agent",
]
