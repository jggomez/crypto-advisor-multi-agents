"""FastMCP server entry point for mcp-coins.

Wires together: FastMCP server → MCP tools → CoinGecko HTTP client.
Exposes the MCP endpoint at POST /mcp using streamable-http transport.
"""

from __future__ import annotations

import os

from fastmcp import FastMCP

from .coingecko import CoinGeckoClient
from .tools import register_tools


def create_server() -> FastMCP:
    """Factory function: build and configure the FastMCP server.

    Instantiates the CoinGeckoClient and registers all MCP tools.
    Separated from main() to allow testing without starting the HTTP server.

    Returns:
        A configured FastMCP instance ready to run.
    """
    mcp = FastMCP(
        name="mcp-coins",
        instructions=(
            "Real-time cryptocurrency price server powered by CoinGecko API. "
            "Available tools:\n"
            "- get_crypto_price: Query prices for any coin in USD, MXN, EUR, or BTC.\n"
            "- convert_usd_to_crypto: Convert a USD amount to its crypto equivalent.\n"
            "- convert_crypto_to_fiat: Convert a crypto amount to USD, MXN, or EUR.\n"
            "- get_supported_coins_info: List popular coin IDs and supported currencies.\n\n"
            "Example: 'What is the price of Bitcoin in Mexican pesos?' → "
            "use get_crypto_price with coins=['bitcoin'], currencies=['mxn']."
        ),
    )
    client = CoinGeckoClient()
    register_tools(mcp, client)
    return mcp


def main() -> None:
    """Start the MCP server with streamable-http transport.

    Reads PORT from environment (Cloud Run injects this automatically).
    Listens on 0.0.0.0 to accept traffic from Cloud Run's proxy.
    """
    mcp = create_server()
    port = int(os.getenv("PORT", "8080"))
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=port,
        path="/mcp",
    )


if __name__ == "__main__":
    main()
