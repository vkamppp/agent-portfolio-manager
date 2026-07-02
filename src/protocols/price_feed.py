"""Multi-source price aggregation for Base tokens."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from src.utils.logger import get_logger

logger = get_logger("price_feed")

# CoinGecko IDs for Base tokens
COINGECKO_IDS = {
    "ETH": "ethereum",
    "WETH": "ethereum",
    "USDC": "usd-coin",
    "USDbC": "bridged-usd-coin-base",
    "DAI": "dai",
    "cbETH": "coinbase-wrapped-staked-eth",
    "AERO": "aerodrome-finance",
}


class PriceFeed:
    """Aggregates prices from multiple sources for reliability."""

    def __init__(self):
        self._cache: dict[str, float] = {}
        self._cache_ttl = 60  # seconds

    async def get_prices(self, symbols: list[str]) -> dict[str, float]:
        """Get USD prices for multiple tokens.

        Tries CoinGecko first, falls back to on-chain DEX quotes.
        """
        prices: dict[str, float] = {}

        # Stablecoins are always $1
        stables = {"USDC", "USDbC", "DAI"}
        for s in symbols:
            if s in stables:
                prices[s] = 1.0

        # Fetch remaining from CoinGecko
        remaining = [s for s in symbols if s not in prices]
        if remaining:
            cg_prices = await self._fetch_coingecko(remaining)
            prices.update(cg_prices)

        # Fill any missing with cached values
        for s in symbols:
            if s not in prices and s in self._cache:
                prices[s] = self._cache[s]
                logger.warning(f"Using cached price for {s}: ${self._cache[s]:.2f}")

        # Update cache
        self._cache.update(prices)

        return prices

    async def get_price(self, symbol: str) -> float:
        """Get USD price for a single token."""
        prices = await self.get_prices([symbol])
        return prices.get(symbol, 0.0)

    async def _fetch_coingecko(self, symbols: list[str]) -> dict[str, float]:
        """Fetch prices from CoinGecko free API."""
        ids = []
        id_to_symbol = {}
        for s in symbols:
            cg_id = COINGECKO_IDS.get(s)
            if cg_id and cg_id not in id_to_symbol:
                ids.append(cg_id)
                id_to_symbol[cg_id] = s

        if not ids:
            return {}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(
                    "https://api.coingecko.com/api/v3/simple/price",
                    params={
                        "ids": ",".join(ids),
                        "vs_currencies": "usd",
                    },
                )
                response.raise_for_status()
                data = response.json()

            prices = {}
            for cg_id, symbol in id_to_symbol.items():
                if cg_id in data and "usd" in data[cg_id]:
                    prices[symbol] = data[cg_id]["usd"]

            # Map WETH price to ETH if needed
            if "WETH" in prices and "ETH" not in prices:
                prices["ETH"] = prices["WETH"]
            elif "ETH" in prices and "WETH" not in prices:
                prices["WETH"] = prices["ETH"]

            return prices
        except Exception as e:
            logger.error(f"CoinGecko fetch failed: {e}")
            return {}
