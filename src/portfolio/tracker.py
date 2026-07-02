"""Portfolio state tracking and valuation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from src.protocols.base_client import BaseClient, TOKEN_REGISTRY
from src.protocols.price_feed import PriceFeed
from src.utils.logger import get_logger
from src.utils.math_utils import raw_to_token

logger = get_logger("tracker")


@dataclass
class TokenHolding:
    """A single token holding with valuation."""
    symbol: str
    address: str
    balance_raw: int
    decimals: int
    balance: float  # Human-readable
    price_usd: float
    value_usd: float
    weight: float = 0.0  # Portfolio weight (0-1)


@dataclass
class PortfolioSnapshot:
    """Complete portfolio state at a point in time."""
    timestamp: datetime
    wallet_address: str
    total_value_usd: float
    holdings: list[TokenHolding]
    weights: dict[str, float]
    chain: str = "base"

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "wallet": self.wallet_address,
            "total_value_usd": round(self.total_value_usd, 2),
            "holdings": [
                {
                    "symbol": h.symbol,
                    "balance": round(h.balance, 6),
                    "price_usd": round(h.price_usd, 4),
                    "value_usd": round(h.value_usd, 2),
                    "weight": round(h.weight, 4),
                }
                for h in self.holdings
            ],
        }


class PortfolioTracker:
    """Tracks portfolio state by reading on-chain balances and prices."""

    def __init__(
        self,
        client: BaseClient,
        price_feed: PriceFeed,
        tracked_tokens: list[str] | None = None,
    ):
        self.client = client
        self.price_feed = price_feed
        self.tracked_tokens = tracked_tokens or ["ETH", "USDC", "cbETH", "DAI"]
        self._history: list[PortfolioSnapshot] = []

    async def get_snapshot(self, wallet_address: str) -> PortfolioSnapshot:
        """Take a full portfolio snapshot with on-chain balances and prices."""
        logger.info(f"Taking portfolio snapshot for {wallet_address}")

        # Fetch all token balances
        holdings: list[TokenHolding] = []
        symbols = list(self.tracked_tokens)

        # Get prices
        prices = await self.price_feed.get_prices(symbols)

        for symbol in symbols:
            token_info = TOKEN_REGISTRY.get(symbol)
            if not token_info:
                logger.warning(f"Unknown token: {symbol}")
                continue

            # Get balance
            if token_info.get("is_native"):
                balance_raw = await self.client.get_eth_balance(wallet_address)
            else:
                balance_raw = await self.client.get_token_balance(
                    token_info["address"], wallet_address
                )

            decimals = token_info["decimals"]
            balance = float(raw_to_token(balance_raw, decimals))
            price = prices.get(symbol, 0.0)
            value = balance * price

            holdings.append(
                TokenHolding(
                    symbol=symbol,
                    address=token_info["address"],
                    balance_raw=balance_raw,
                    decimals=decimals,
                    balance=balance,
                    price_usd=price,
                    value_usd=value,
                )
            )

        # Calculate weights
        total_value = sum(h.value_usd for h in holdings)
        weights: dict[str, float] = {}
        for h in holdings:
            h.weight = h.value_usd / total_value if total_value > 0 else 0.0
            weights[h.symbol] = h.weight

        snapshot = PortfolioSnapshot(
            timestamp=datetime.now(timezone.utc),
            wallet_address=wallet_address,
            total_value_usd=total_value,
            holdings=holdings,
            weights=weights,
        )

        self._history.append(snapshot)
        logger.info(
            f"Portfolio snapshot: ${total_value:.2f} total, "
            f"{len(holdings)} tokens tracked"
        )

        return snapshot

    @property
    def history(self) -> list[PortfolioSnapshot]:
        """Get historical snapshots."""
        return list(self._history)

    @property
    def latest(self) -> PortfolioSnapshot | None:
        """Get the most recent snapshot."""
        return self._history[-1] if self._history else None
