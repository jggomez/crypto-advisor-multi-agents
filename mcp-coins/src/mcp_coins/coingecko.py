"""CoinGecko API async HTTP client.

Responsibility: All network communication with CoinGecko REST API.
No business logic beyond HTTP request/response handling.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"


class CoinGeckoError(Exception):
    """Raised when CoinGecko API returns an error."""


class CoinGeckoClient:
    """Async HTTP client for the CoinGecko public (Demo) API.

    Usage:
        client = CoinGeckoClient()
        prices = await client.get_price(["bitcoin"], ["usd", "mxn", "eur"])
    """

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key or os.getenv("COINGECKO_API_KEY")
        headers: dict[str, str] = {"accept": "application/json"}
        if self._api_key:
            headers["x-cg-demo-api-key"] = self._api_key

        self._client = httpx.AsyncClient(
            base_url=COINGECKO_BASE_URL,
            headers=headers,
            timeout=10.0,
        )

    async def get_price(
        self,
        coin_ids: list[str],
        vs_currencies: list[str],
        include_24h_change: bool = True,
    ) -> dict[str, Any]:
        """Fetch current prices for a list of coins in the specified currencies.

        Args:
            coin_ids: CoinGecko coin IDs (e.g., ["bitcoin", "ethereum"]).
            vs_currencies: Target fiat/crypto currencies (e.g., ["usd", "mxn", "eur"]).
            include_24h_change: Whether to include the 24-hour price change percentage.

        Returns:
            Nested dict: {coin_id: {currency: price, ...}, ...}

        Raises:
            CoinGeckoError: On HTTP errors or unexpected responses.
        """
        params: dict[str, str] = {
            "ids": ",".join(coin_ids),
            "vs_currencies": ",".join(vs_currencies),
            "include_24hr_change": str(include_24h_change).lower(),
        }
        try:
            response = await self._client.get("/simple/price", params=params)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise CoinGeckoError(
                f"CoinGecko API error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise CoinGeckoError(f"Network error contacting CoinGecko: {exc}") from exc

        data = response.json()
        if not data:
            raise CoinGeckoError(
                f"No data returned for coins: {coin_ids}. "
                "Verify coin IDs are valid CoinGecko identifiers."
            )
        return data

    async def get_supported_currencies(self) -> list[str]:
        """Return the list of supported vs_currencies from CoinGecko.

        Returns:
            Sorted list of currency codes (e.g., ["usd", "eur", "mxn", ...]).

        Raises:
            CoinGeckoError: On HTTP or network errors.
        """
        try:
            response = await self._client.get("/simple/supported_vs_currencies")
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise CoinGeckoError(
                f"CoinGecko API error {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise CoinGeckoError(f"Network error contacting CoinGecko: {exc}") from exc

        return sorted(response.json())

    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> CoinGeckoClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()
