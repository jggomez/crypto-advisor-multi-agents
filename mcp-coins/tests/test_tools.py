"""Unit tests for mcp-coins MCP tools.

Uses mocked CoinGeckoClient so tests are deterministic and require no network.
Pattern: Arrange → Act → Assert (AAA).
Naming: test_<unit>_<scenario>_<expected_outcome>

FastMCP 3.x API:
- mcp.list_tools() is async and returns List[FunctionTool]
- Each tool has .name (str) and .fn (callable)
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

import pytest
from fastmcp import FastMCP

from mcp_coins.coingecko import CoinGeckoError
from mcp_coins.tools import register_tools

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def mock_client() -> AsyncMock:
    """Return a mocked CoinGeckoClient with sensible BTC/ETH price data."""
    client = AsyncMock()
    client.get_price.return_value = {
        "bitcoin": {
            "usd": 65000.0,
            "mxn": 1105000.0,
            "eur": 59800.0,
            "usd_24h_change": 2.35,
        },
        "ethereum": {
            "usd": 3400.0,
            "mxn": 57800.0,
            "eur": 3130.0,
            "usd_24h_change": -0.87,
        },
    }
    client.get_supported_currencies.return_value = ["eur", "mxn", "usd", "btc"]
    return client


@pytest.fixture
def mcp_with_tools(mock_client: AsyncMock) -> tuple[FastMCP, AsyncMock]:
    """Return a FastMCP instance with tools registered against the mock client."""
    mcp = FastMCP("test-mcp-coins")
    register_tools(mcp, mock_client)
    return mcp, mock_client


# Helper: extract the underlying function from a registered tool by name
async def get_tool_fn(mcp: FastMCP, tool_name: str):
    """Extract the callable from a registered FastMCP tool by name (FastMCP 3.x)."""
    tools = await mcp.list_tools()
    for tool in tools:
        if tool.name == tool_name:
            return tool.fn
    available = [t.name for t in tools]
    raise KeyError(f"Tool '{tool_name}' not found. Available: {available}")


# ── get_crypto_price ──────────────────────────────────────────────────────────


class TestGetCryptoPrice:
    @pytest.mark.asyncio
    async def test_get_crypto_price_single_coin_returns_price_dict(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        client.get_price.return_value = {
            "bitcoin": {"usd": 65000.0, "mxn": 1105000.0, "eur": 59800.0}
        }
        fn = await get_tool_fn(mcp, "get_crypto_price")

        # Act
        result: dict[str, Any] = await fn(coins=["bitcoin"], currencies=["usd", "mxn", "eur"])

        # Assert
        assert "prices" in result
        assert result["prices"]["bitcoin"]["usd"] == 65000.0
        assert result["prices"]["bitcoin"]["mxn"] == 1105000.0
        assert result["source"] == "CoinGecko"
        client.get_price.assert_called_once_with(
            ["bitcoin"], ["usd", "mxn", "eur"], include_24h_change=True
        )

    @pytest.mark.asyncio
    async def test_get_crypto_price_multiple_coins_returns_all_prices(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        fn = await get_tool_fn(mcp, "get_crypto_price")

        # Act
        result = await fn(coins=["bitcoin", "ethereum"], currencies=["usd"])

        # Assert
        assert "bitcoin" in result["prices"]
        assert "ethereum" in result["prices"]

    @pytest.mark.asyncio
    async def test_get_crypto_price_defaults_to_usd_mxn_eur(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        fn = await get_tool_fn(mcp, "get_crypto_price")

        # Act
        result = await fn(coins=["bitcoin"])

        # Assert — default currencies applied
        client.get_price.assert_called_once_with(
            ["bitcoin"], ["usd", "mxn", "eur"], include_24h_change=True
        )
        assert result["currencies"] == ["usd", "mxn", "eur"]

    @pytest.mark.asyncio
    async def test_get_crypto_price_unsupported_currency_returns_error(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "get_crypto_price")

        # Act
        result = await fn(coins=["bitcoin"], currencies=["gbp"])

        # Assert
        assert "error" in result
        assert "gbp" in result["error"]

    @pytest.mark.asyncio
    async def test_get_crypto_price_api_error_returns_error_dict(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        client.get_price.side_effect = CoinGeckoError("Rate limit exceeded")
        fn = await get_tool_fn(mcp, "get_crypto_price")

        # Act
        result = await fn(coins=["bitcoin"], currencies=["usd"])

        # Assert — graceful error, not exception propagation
        assert "error" in result
        assert "Rate limit" in result["error"]


# ── convert_usd_to_crypto ─────────────────────────────────────────────────────


class TestConvertUsdToCrypto:
    @pytest.mark.asyncio
    async def test_convert_usd_to_crypto_calculates_correct_amount(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        client.get_price.return_value = {"bitcoin": {"usd": 65000.0}}
        fn = await get_tool_fn(mcp, "convert_usd_to_crypto")

        # Act — $130 at $65,000/BTC = 0.002 BTC
        result = await fn(usd_amount=130.0, coin="bitcoin")

        # Assert
        assert result["crypto_amount"] == 0.002
        assert result["price_per_coin_usd"] == 65000.0
        assert result["usd_amount"] == 130.0
        assert result["coin"] == "bitcoin"

    @pytest.mark.asyncio
    async def test_convert_usd_to_crypto_negative_amount_returns_error(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "convert_usd_to_crypto")

        # Act
        result = await fn(usd_amount=-50.0, coin="bitcoin")

        # Assert
        assert "error" in result

    @pytest.mark.asyncio
    async def test_convert_usd_to_crypto_zero_amount_returns_error(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "convert_usd_to_crypto")

        # Act
        result = await fn(usd_amount=0.0, coin="bitcoin")

        # Assert
        assert "error" in result

    @pytest.mark.asyncio
    async def test_convert_usd_to_crypto_api_error_returns_error_dict(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        client.get_price.side_effect = CoinGeckoError("Coin not found")
        fn = await get_tool_fn(mcp, "convert_usd_to_crypto")

        # Act
        result = await fn(usd_amount=100.0, coin="invalidcoin")

        # Assert
        assert "error" in result


# ── convert_crypto_to_fiat ────────────────────────────────────────────────────


class TestConvertCryptoToFiat:
    @pytest.mark.asyncio
    async def test_convert_crypto_to_fiat_calculates_correct_mxn(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        client.get_price.return_value = {"bitcoin": {"mxn": 1105000.0}}
        fn = await get_tool_fn(mcp, "convert_crypto_to_fiat")

        # Act — 0.5 BTC at 1,105,000 MXN/BTC = 552,500 MXN
        result = await fn(crypto_amount=0.5, coin="bitcoin", currency="mxn")

        # Assert
        assert result["fiat_value"] == 552500.0
        assert result["price_per_coin"] == 1105000.0
        assert result["currency"] == "mxn"

    @pytest.mark.asyncio
    async def test_convert_crypto_to_fiat_unsupported_currency_returns_error(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "convert_crypto_to_fiat")

        # Act
        result = await fn(crypto_amount=1.0, coin="bitcoin", currency="gbp")

        # Assert
        assert "error" in result

    @pytest.mark.asyncio
    async def test_convert_crypto_to_fiat_negative_amount_returns_error(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "convert_crypto_to_fiat")

        # Act
        result = await fn(crypto_amount=-1.0, coin="bitcoin", currency="usd")

        # Assert
        assert "error" in result


# ── get_supported_coins_info ──────────────────────────────────────────────────


class TestGetSupportedCoinsInfo:
    @pytest.mark.asyncio
    async def test_get_supported_coins_info_returns_popular_coins_map(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, _ = mcp_with_tools
        fn = await get_tool_fn(mcp, "get_supported_coins_info")

        # Act
        result = await fn()

        # Assert
        assert "popular_coins" in result
        assert "Bitcoin" in result["popular_coins"]
        assert result["popular_coins"]["Bitcoin"] == "bitcoin"
        assert "supported_currencies" in result
        assert "usd" in result["supported_currencies"]
        assert "mxn" in result["supported_currencies"]
        assert "eur" in result["supported_currencies"]

    @pytest.mark.asyncio
    async def test_get_supported_coins_info_does_not_call_api(
        self, mcp_with_tools: tuple[FastMCP, AsyncMock]
    ) -> None:
        # Arrange
        mcp, client = mcp_with_tools
        fn = await get_tool_fn(mcp, "get_supported_coins_info")

        # Act
        await fn()

        # Assert — this tool is purely local, no API calls needed
        client.get_price.assert_not_called()
        client.get_supported_currencies.assert_not_called()
