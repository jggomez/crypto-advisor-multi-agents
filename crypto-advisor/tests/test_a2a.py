"""TDD Unit tests for A2A (Agent-to-Agent) protocol integration in crypto_advisor.

Tests verify:
- Creation of A2A AgentCard for crypto_advisor and sub-agents
- Configuration of A2A server application via ADK's to_a2a utility
- Proper schemas and metadata for A2A agent-to-agent communication
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch


class TestA2AIntegration:
    @patch("crypto_advisor.a2a.to_a2a")
    def test_create_a2a_app_calls_adk_to_a2a(
        self,
        mock_to_a2a: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.a2a import create_a2a_app

        fake_agent = MagicMock(name="root_agent")
        mock_to_a2a.return_value = MagicMock(name="starlette_app")

        # Act
        app = create_a2a_app(agent=fake_agent, port=8001)

        # Assert
        assert app is mock_to_a2a.return_value
        mock_to_a2a.assert_called_once_with(fake_agent, port=8001)

    def test_get_agent_card_metadata(self) -> None:
        # Arrange
        from crypto_advisor.a2a import get_agent_card_info

        # Act
        card = get_agent_card_info()

        # Assert
        assert card["name"] == "crypto_advisor"
        assert "cryptocurrency" in card["description"].lower()
        assert "topics" in card
        assert "skills" in card
