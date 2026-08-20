"""Integration tests for mcp-coins server creation and configuration.

Tests the create_server() factory without starting the HTTP listener.
Uses FastMCP 3.x API: mcp.list_tools() is async.
Pattern: Arrange → Act → Assert (AAA).
"""

from __future__ import annotations

import pytest
from fastmcp import FastMCP

from mcp_coins.server import create_server


class TestCreateServer:
    def test_create_server_returns_fastmcp_instance(self) -> None:
        # Arrange + Act
        mcp = create_server()

        # Assert
        assert isinstance(mcp, FastMCP)

    def test_create_server_has_correct_name(self) -> None:
        # Arrange + Act
        mcp = create_server()

        # Assert
        assert mcp.name == "mcp-coins"

    def test_create_server_has_non_empty_instructions(self) -> None:
        # Arrange + Act
        mcp = create_server()

        # Assert
        assert mcp.instructions
        assert len(mcp.instructions) > 10

    @pytest.mark.asyncio
    async def test_create_server_registers_four_tools(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()
        tool_names = [t.name for t in tools]

        # Assert — all 4 expected tools are registered
        assert len(tool_names) == 4

    @pytest.mark.asyncio
    async def test_create_server_includes_get_crypto_price_tool(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()
        tool_names = [t.name for t in tools]

        # Assert
        assert "get_crypto_price" in tool_names

    @pytest.mark.asyncio
    async def test_create_server_includes_convert_usd_to_crypto_tool(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()
        tool_names = [t.name for t in tools]

        # Assert
        assert "convert_usd_to_crypto" in tool_names

    @pytest.mark.asyncio
    async def test_create_server_includes_convert_crypto_to_fiat_tool(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()
        tool_names = [t.name for t in tools]

        # Assert
        assert "convert_crypto_to_fiat" in tool_names

    @pytest.mark.asyncio
    async def test_create_server_includes_get_supported_coins_info_tool(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()
        tool_names = [t.name for t in tools]

        # Assert
        assert "get_supported_coins_info" in tool_names

    @pytest.mark.asyncio
    async def test_create_server_tools_have_descriptions(self) -> None:
        # Arrange + Act
        mcp = create_server()
        tools = await mcp.list_tools()

        # Assert — every tool must have a non-empty docstring/description
        for tool in tools:
            assert tool.description, f"Tool '{tool.name}' has no description"
            assert len(tool.description) > 10, f"Tool '{tool.name}' description is too short"
