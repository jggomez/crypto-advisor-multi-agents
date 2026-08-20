"""A2A (Agent-to-Agent) Protocol Integration for Crypto Advisor System.

Provides utilities for:
- Exporting the root_agent or sub-agents as A2A compatible services
- Generating AgentCard metadata compliant with the A2A specification
- Direct integration with ADK's to_a2a runtime
"""

from __future__ import annotations

from typing import Any

from google.adk.a2a.utils.agent_to_a2a import to_a2a
from google.adk.agents import BaseAgent

from .agent import root_agent


def get_agent_card_info() -> dict[str, Any]:
    """Return AgentCard descriptive metadata for A2A discovery."""
    return {
        "name": "crypto_advisor",
        "description": (
            "Autonomous multi-agent cryptocurrency intelligence system. "
            "Coordinates parallel live price fetching and market search research "
            "to produce comprehensive technical market reports."
        ),
        "version": "1.0.0",
        "topics": ["cryptocurrency", "finance", "bitcoin", "ethereum", "market_analysis"],
        "skills": [
            "real_time_crypto_prices",
            "fiat_crypto_conversions",
            "market_trend_research",
            "technical_reporting",
        ],
        "endpoints": {
            "a2a_agent_card": "/.well-known/agent-card.json",
            "tasks": "/tasks/send",
        },
    }


def create_a2a_app(agent: BaseAgent | None = None, port: int = 8001) -> Any:
    """Create an A2A server application exposing the agent over A2A protocol.

    Args:
        agent: The ADK agent to expose. Defaults to the root_agent.
        port: The network port to bind.

    Returns:
        Starlette application configured with A2A protocol endpoints.
    """
    target_agent = agent or root_agent
    return to_a2a(target_agent, port=port)
