"""MCP tool definitions for the mcp-coins server.

Responsibility: Define and register FastMCP tools.
Each tool is a single async function with clear docstring used as MCP tool description.
"""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from .coingecko import CoinGeckoClient, CoinGeckoError

# Reference map of popular coins (name → CoinGecko ID)
POPULAR_COINS: dict[str, str] = {
    "Bitcoin": "bitcoin",
    "Ethereum": "ethereum",
    "Solana": "solana",
    "BNB": "binancecoin",
    "XRP": "ripple",
    "USDC": "usd-coin",
    "Cardano": "cardano",
    "Avalanche": "avalanche-2",
    "Dogecoin": "dogecoin",
    "Polkadot": "polkadot",
    "Chainlink": "chainlink",
    "Litecoin": "litecoin",
    "Uniswap": "uniswap",
    "TRON": "tron",
    "Stellar": "stellar",
}

SUPPORTED_CURRENCIES: list[str] = ["usd", "mxn", "eur", "btc"]


def _to_list(value: str | list[str]) -> list[str]:
    """Normalize a string or list of strings into a list.

    Some MCP clients (e.g. MCP Inspector) send a single value as a plain
    string instead of a JSON array. This helper splits comma-separated
    strings so tools work regardless of the caller's serialization.

    Examples:
        'bitcoin'            → ['bitcoin']
        'bitcoin,ethereum'   → ['bitcoin', 'ethereum']
        ['bitcoin']          → ['bitcoin']
    """
    if isinstance(value, list):
        return [v.strip() for v in value]
    return [v.strip() for v in value.split(",") if v.strip()]


def register_tools(mcp: FastMCP, client: CoinGeckoClient) -> None:
    """Register all MCP tools on the given FastMCP instance.

    Args:
        mcp: The FastMCP server instance to attach tools to.
        client: Shared CoinGeckoClient used across all tool calls.
    """

    @mcp.tool()
    async def get_crypto_price(
        coins: str | list[str],
        currencies: str | list[str] | None = None,
    ) -> dict[str, Any]:
        """Get real-time price of one or more cryptocurrencies in multiple currencies.

        Queries the CoinGecko API for the current price of each requested coin
        and returns prices in all requested fiat/crypto currencies. Also includes
        the 24-hour percentage change when available.

        Args:
            coins: Coin ID(s) to query. Accepts a single string ("bitcoin"),
                   a comma-separated string ("bitcoin,ethereum"), or a list.
                   Use get_supported_coins_info to discover valid IDs.
            currencies: Target currency codes. Accepts a single string ("usd"),
                        a comma-separated string ("usd,mxn,eur"), or a list.
                        Supported: "usd", "mxn", "eur", "btc".
                        Defaults to ["usd", "mxn", "eur"] if not specified.

        Returns:
            A dictionary with:
            - "prices": nested dict {coin_id: {currency: price, ...}}
            - "currencies": the currencies requested
            - "coins": the coin IDs requested
            - "source": "CoinGecko"

        Example response:
            {
              "prices": {
                "bitcoin": {"usd": 65000.0, "mxn": 1105000.0, "eur": 59800.0},
                "ethereum": {"usd": 3400.0, "mxn": 57800.0, "eur": 3130.0}
              },
              "currencies": ["usd", "mxn", "eur"],
              "coins": ["bitcoin", "ethereum"],
              "source": "CoinGecko"
            }
        """
        # Normalize: accept both plain string and list (MCP Inspector compat)
        coins_list = [c.lower() for c in _to_list(coins)]
        currencies_list = (
            [c.lower() for c in _to_list(currencies)] if currencies else ["usd", "mxn", "eur"]
        )

        invalid_currencies = [c for c in currencies_list if c not in SUPPORTED_CURRENCIES]
        if invalid_currencies:
            return {
                "error": f"Unsupported currencies: {invalid_currencies}. "
                f"Supported: {SUPPORTED_CURRENCIES}"
            }

        try:
            data = await client.get_price(coins_list, currencies_list, include_24h_change=True)
        except CoinGeckoError as exc:
            return {"error": str(exc)}

        return {
            "prices": data,
            "currencies": currencies_list,
            "coins": coins_list,
            "source": "CoinGecko",
        }

    @mcp.tool()
    async def convert_usd_to_crypto(
        usd_amount: float,
        coin: str = "bitcoin",
    ) -> dict[str, Any]:
        """Convert a USD amount to its equivalent in a cryptocurrency.

        Fetches the current USD price for the given coin from CoinGecko
        and calculates how much of that cryptocurrency the USD amount buys.

        Args:
            usd_amount: Amount in US Dollars to convert (must be positive).
                        Example: 100.0 converts $100 USD to crypto.
            coin: Target cryptocurrency CoinGecko ID.
                  Defaults to "bitcoin". Examples: "ethereum", "solana", "dogecoin".

        Returns:
            A dictionary with:
            - "usd_amount": the input USD amount
            - "coin": the target cryptocurrency ID
            - "crypto_amount": equivalent amount in the cryptocurrency (8 decimal places)
            - "price_per_coin_usd": current USD price per 1 unit of the coin

        Example response for convert_usd_to_crypto(usd_amount=100, coin="bitcoin"):
            {
              "usd_amount": 100.0,
              "coin": "bitcoin",
              "crypto_amount": 0.00153846,
              "price_per_coin_usd": 65000.0
            }
        """
        if usd_amount <= 0:
            return {"error": "usd_amount must be a positive number."}

        coin = coin.lower().strip()

        try:
            data = await client.get_price([coin], ["usd"])
        except CoinGeckoError as exc:
            return {"error": str(exc)}

        if coin not in data or "usd" not in data[coin]:
            return {"error": f"Could not retrieve USD price for coin '{coin}'."}

        price_usd: float = data[coin]["usd"]
        if price_usd <= 0:
            return {"error": f"Invalid price returned for '{coin}': {price_usd}"}

        crypto_amount = round(usd_amount / price_usd, 8)

        return {
            "usd_amount": usd_amount,
            "coin": coin,
            "crypto_amount": crypto_amount,
            "price_per_coin_usd": price_usd,
        }

    @mcp.tool()
    async def convert_crypto_to_fiat(
        crypto_amount: float,
        coin: str = "bitcoin",
        currency: str = "usd",
    ) -> dict[str, Any]:
        """Convert an amount of cryptocurrency to its fiat currency equivalent.

        Fetches the current price of the coin in the requested currency
        and returns the converted fiat value.

        Args:
            crypto_amount: Amount of the cryptocurrency to convert (must be positive).
                           Example: 0.5 for half a Bitcoin.
            coin: Source cryptocurrency CoinGecko ID.
                  Defaults to "bitcoin". Examples: "ethereum", "solana".
            currency: Target fiat currency code.
                      Supported: "usd", "mxn", "eur".
                      Defaults to "usd".

        Returns:
            A dictionary with:
            - "crypto_amount": the input crypto amount
            - "coin": the source cryptocurrency ID
            - "currency": the target fiat currency
            - "fiat_value": the equivalent fiat value (2 decimal places)
            - "price_per_coin": current price per 1 unit of coin in target currency

        Example response for convert_crypto_to_fiat(0.5, "bitcoin", "mxn"):
            {
              "crypto_amount": 0.5,
              "coin": "bitcoin",
              "currency": "mxn",
              "fiat_value": 552500.0,
              "price_per_coin": 1105000.0
            }
        """
        if crypto_amount <= 0:
            return {"error": "crypto_amount must be a positive number."}

        coin = coin.lower().strip()
        currency = currency.lower().strip()

        if currency not in ["usd", "mxn", "eur"]:
            return {"error": f"Unsupported currency '{currency}'. Supported: usd, mxn, eur"}

        try:
            data = await client.get_price([coin], [currency])
        except CoinGeckoError as exc:
            return {"error": str(exc)}

        if coin not in data or currency not in data[coin]:
            return {"error": f"Could not retrieve {currency.upper()} price for coin '{coin}'."}

        price_per_coin: float = data[coin][currency]
        fiat_value = round(crypto_amount * price_per_coin, 2)

        return {
            "crypto_amount": crypto_amount,
            "coin": coin,
            "currency": currency,
            "fiat_value": fiat_value,
            "price_per_coin": price_per_coin,
        }

    @mcp.tool()
    async def get_supported_coins_info() -> dict[str, Any]:
        """Get a reference list of popular cryptocurrency IDs supported by CoinGecko.

        Returns a catalog of well-known cryptocurrencies with their CoinGecko IDs,
        which can be passed to other tools like get_crypto_price or convert_usd_to_crypto.

        Returns:
            A dictionary with:
            - "popular_coins": map of display name → CoinGecko coin ID
            - "supported_currencies": list of valid currency codes for this server
            - "note": usage hint for calling other tools

        Example response:
            {
              "popular_coins": {
                "Bitcoin": "bitcoin",
                "Ethereum": "ethereum",
                ...
              },
              "supported_currencies": ["usd", "mxn", "eur", "btc"],
              "note": "Pass coin IDs (the values) to get_crypto_price or convert_usd_to_crypto."
            }
        """
        return {
            "popular_coins": POPULAR_COINS,
            "supported_currencies": SUPPORTED_CURRENCIES,
            "note": (
                "Pass coin IDs (the values) to get_crypto_price or convert_usd_to_crypto. "
                "For more coins visit: https://www.coingecko.com/en/coins"
            ),
        }
