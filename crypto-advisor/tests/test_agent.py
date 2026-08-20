"""TDD Test Suite for Multi-Agent Crypto Advisor System.

Tests cover:
- AgentConfig data class construction and env loading
- Price Agent (LlmAgent with McpToolset, output_key='crypto_prices')
- Research Agent (LlmAgent with google_search tool, output_key='market_research')
- Parallel Data Gatherer (ParallelAgent containing price_agent and research_agent)
- Reporter Agent (LlmAgent synthesizing {crypto_prices} and {market_research})
- Root Agent (SequentialAgent orchestrating [parallel_gatherer, reporter_agent])
- System Instructions and Prompt Contracts for each specialized agent

All external network/LLM/MCP calls are mocked for deterministic and fast execution.
Pattern: Arrange -> Act -> Assert (AAA)
Naming: test_<unit>_<scenario>_<expected_outcome>
"""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

# ── AgentConfig Tests ──────────────────────────────────────────────────────────


class TestAgentConfig:
    def test_agent_config_uses_env_model_when_set(self) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig

        # Act
        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://host/mcp")

        # Assert
        assert cfg.model == "gemini-3.1-flash-lite"

    def test_agent_config_uses_env_mcp_url(self) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig

        # Act
        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://custom:9090/mcp")

        # Assert
        assert cfg.mcp_server_url == "http://custom:9090/mcp"

    def test_agent_config_from_env_reads_agent_model(self) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig

        with patch.dict(
            os.environ, {"AGENT_MODEL": "gemini-3.1-flash-lite", "MCP_SERVER_URL": "http://x/mcp"}
        ):
            # Act
            cfg = AgentConfig.from_env()

        # Assert
        assert cfg.model == "gemini-3.1-flash-lite"

    def test_agent_config_from_env_falls_back_to_default_model(self) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig

        with patch.dict(os.environ, {"MCP_SERVER_URL": "http://x/mcp"}, clear=True):
            # Act
            cfg = AgentConfig.from_env()

        # Assert
        assert cfg.model
        assert "gemini" in cfg.model.lower()

    def test_agent_config_from_env_falls_back_to_default_mcp_url(self) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig

        with patch.dict(os.environ, {"AGENT_MODEL": "gemini-3.1-flash-lite"}, clear=True):
            # Act
            cfg = AgentConfig.from_env()

        # Assert
        assert "localhost" in cfg.mcp_server_url
        assert "/mcp" in cfg.mcp_server_url


# ── Price Agent Tests ─────────────────────────────────────────────────────────


class TestPriceAgent:
    @patch("crypto_advisor.agent.McpToolset")
    @patch("crypto_advisor.agent.StreamableHTTPConnectionParams")
    @patch("crypto_advisor.agent.Agent")
    def test_build_price_agent_configures_name_and_output_key(
        self,
        mock_agent_cls: MagicMock,
        mock_params_cls: MagicMock,
        mock_toolset_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig, build_price_agent

        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        build_price_agent(cfg)

        # Assert
        call_kwargs = mock_agent_cls.call_args.kwargs
        assert call_kwargs["name"] == "price_agent"
        assert call_kwargs["output_key"] == "crypto_prices"
        assert call_kwargs["model"] == "gemini-3.1-flash-lite"

    @patch("crypto_advisor.agent.McpToolset")
    @patch("crypto_advisor.agent.StreamableHTTPConnectionParams")
    @patch("crypto_advisor.agent.Agent")
    def test_build_price_agent_includes_mcp_toolset(
        self,
        mock_agent_cls: MagicMock,
        mock_params_cls: MagicMock,
        mock_toolset_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig, build_price_agent

        fake_toolset = MagicMock(name="mcp_toolset")
        mock_toolset_cls.return_value = fake_toolset
        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        build_price_agent(cfg)

        # Assert
        call_kwargs = mock_agent_cls.call_args.kwargs
        assert fake_toolset in call_kwargs["tools"]


# ── Research Agent Tests ──────────────────────────────────────────────────────


class TestResearchAgent:
    @patch("crypto_advisor.agent.Agent")
    def test_build_research_agent_configures_name_and_output_key(
        self,
        mock_agent_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig, build_research_agent

        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        build_research_agent(cfg)

        # Assert
        call_kwargs = mock_agent_cls.call_args.kwargs
        assert call_kwargs["name"] == "research_agent"
        assert call_kwargs["output_key"] == "market_research"
        assert call_kwargs["model"] == "gemini-3.1-flash-lite"

    @patch("crypto_advisor.agent.Agent")
    def test_build_research_agent_includes_google_search_tool(
        self,
        mock_agent_cls: MagicMock,
    ) -> None:
        # Arrange
        from google.adk.tools.google_search_tool import GoogleSearchTool

        from crypto_advisor.agent import AgentConfig, build_research_agent

        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        build_research_agent(cfg)

        # Assert
        call_kwargs = mock_agent_cls.call_args.kwargs
        tools = call_kwargs["tools"]
        assert any(
            isinstance(t, GoogleSearchTool) or getattr(t, "name", "") == "google_search"
            for t in tools
        )


# ── Parallel Gatherer & Reporter Agent Tests ──────────────────────────────────


class TestParallelAndReporterAgents:
    @patch("crypto_advisor.agent.ParallelAgent")
    def test_build_parallel_gatherer_assembles_subagents(
        self,
        mock_parallel_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import build_parallel_gatherer

        mock_price = MagicMock(name="price_agent")
        mock_research = MagicMock(name="research_agent")

        # Act
        build_parallel_gatherer(mock_price, mock_research)

        # Assert
        call_kwargs = mock_parallel_cls.call_args.kwargs
        assert call_kwargs["name"] == "data_gatherer"
        assert mock_price in call_kwargs["sub_agents"]
        assert mock_research in call_kwargs["sub_agents"]

    @patch("crypto_advisor.agent.Agent")
    def test_build_reporter_agent_configures_name_and_instructions(
        self,
        mock_agent_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig, build_reporter_agent

        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        build_reporter_agent(cfg)

        # Assert
        call_kwargs = mock_agent_cls.call_args.kwargs
        assert call_kwargs["name"] == "reporter_agent"
        assert call_kwargs["model"] == "gemini-3.1-flash-lite"
        instruction = call_kwargs["instruction"]
        assert "{crypto_prices}" in instruction
        assert "{market_research}" in instruction


# ── Full Multi-Agent Orchestration (Root Agent) ───────────────────────────────


class TestRootAgentOrchestrator:
    @patch("crypto_advisor.agent.SequentialAgent")
    @patch("crypto_advisor.agent.build_reporter_agent")
    @patch("crypto_advisor.agent.build_parallel_gatherer")
    @patch("crypto_advisor.agent.build_research_agent")
    @patch("crypto_advisor.agent.build_price_agent")
    def test_build_crypto_advisor_system_orchestrates_pipeline(
        self,
        mock_build_price: MagicMock,
        mock_build_research: MagicMock,
        mock_build_parallel: MagicMock,
        mock_build_reporter: MagicMock,
        mock_seq_cls: MagicMock,
    ) -> None:
        # Arrange
        from crypto_advisor.agent import AgentConfig, build_crypto_advisor_system

        mock_gatherer = MagicMock(name="gatherer")
        mock_reporter = MagicMock(name="reporter")
        mock_build_parallel.return_value = mock_gatherer
        mock_build_reporter.return_value = mock_reporter
        mock_seq = MagicMock(name="sequential_root")
        mock_seq_cls.return_value = mock_seq

        cfg = AgentConfig(model="gemini-3.1-flash-lite", mcp_server_url="http://x/mcp")

        # Act
        result = build_crypto_advisor_system(cfg)

        # Assert
        assert result is mock_seq
        mock_seq_cls.assert_called_once_with(
            name="crypto_advisor",
            sub_agents=[mock_gatherer, mock_reporter],
            description="Multi-agent cryptocurrency analysis and technical reporting system.",
        )


# ── Instruction & Prompt Quality Contracts ────────────────────────────────────


class TestAgentInstructionContracts:
    def test_price_agent_instruction_mentions_tools_and_currencies(self) -> None:
        # Arrange
        from crypto_advisor.agent import PRICE_AGENT_INSTRUCTION

        # Assert
        assert "get_crypto_price" in PRICE_AGENT_INSTRUCTION
        assert "usd" in PRICE_AGENT_INSTRUCTION.lower()
        assert "mxn" in PRICE_AGENT_INSTRUCTION.lower()
        assert "eur" in PRICE_AGENT_INSTRUCTION.lower()

    def test_research_agent_instruction_mentions_google_search_and_trends(self) -> None:
        # Arrange
        from crypto_advisor.agent import RESEARCH_AGENT_INSTRUCTION

        # Assert
        lower = RESEARCH_AGENT_INSTRUCTION.lower()
        assert "search" in lower or "investig" in lower
        assert "trend" in lower or "tendencia" in lower
        assert "market" in lower or "mercado" in lower

    def test_reporter_agent_instruction_mentions_synthesis_and_no_financial_advice(self) -> None:
        # Arrange
        from crypto_advisor.agent import REPORTER_AGENT_INSTRUCTION

        # Assert
        assert "{crypto_prices}" in REPORTER_AGENT_INSTRUCTION
        assert "{market_research}" in REPORTER_AGENT_INSTRUCTION
        lower = REPORTER_AGENT_INSTRUCTION.lower()
        assert "financial advice" in lower or "asesor" in lower or "consejo" in lower


# ── Module Export Tests ───────────────────────────────────────────────────────


class TestPackageExports:
    def test_package_exports_root_and_subagents(self) -> None:
        # Arrange + Act
        import crypto_advisor

        # Assert
        assert hasattr(crypto_advisor, "root_agent")
        assert hasattr(crypto_advisor, "price_agent")
        assert hasattr(crypto_advisor, "research_agent")
        assert hasattr(crypto_advisor, "reporter_agent")
