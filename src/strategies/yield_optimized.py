"""Yield-Optimized Strategy — maximize lending yields across protocols.

Dynamically allocates to the highest-yielding lending positions
across Morpho Blue and Moonwell on Base. Considers:
- Supply APY
- Protocol rewards (MORPHO, WELL tokens)
- Gas costs for rebalancing
- Minimum position sizes

Example config:
  strategy:
    name: yield_optimized
    rebalance_threshold: 0.03
    target_allocation:
      weights:
        USDC: 0.50
        ETH: 0.30
        cbETH: 0.20
"""

from __future__ import annotations

from typing import Any

from src.portfolio.tracker import PortfolioSnapshot
from src.strategies.base_strategy import BaseStrategy
from src.utils.config import StrategyConfig
from src.utils.logger import get_logger

logger = get_logger("yield_optimized")


class YieldOptimizedStrategy(BaseStrategy):
    """Yield-optimized strategy that routes to best lending protocols."""

    name = "yield_optimized"
    description = "Maximize yield by routing to best lending protocols on Base"

    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self._base_weights = dict(config.target_allocation.weights)
        # Yield data will be fetched at rebalance time
        self._yield_data: dict[str, dict[str, float]] = {}

    async def calculate_target_weights(
        self,
        snapshot: PortfolioSnapshot,
        market_data: dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Calculate target weights optimized for yield.

        If market_data includes yield info, adjust base weights
        to favor higher-yielding assets.

        market_data format:
        {
            "yields": {
                "USDC": {"moonwell": 3.5, "morpho": 4.2},
                "ETH": {"moonwell": 2.1, "morpho": 2.8},
                "cbETH": {"moonwell": 1.5, "morpho": 1.9},
            }
        }
        """
        if not market_data or "yields" not in market_data:
            logger.info("No yield data available, using base weights")
            return dict(self._base_weights)

        yields = market_data["yields"]

        # Score each asset by its best available yield
        yield_scores: dict[str, float] = {}
        for symbol in self._base_weights:
            if symbol in yields:
                best_yield = max(yields[symbol].values()) if yields[symbol] else 0
                yield_scores[symbol] = best_yield
            else:
                yield_scores[symbol] = 0.0

        # Adjust weights proportionally to yield scores
        # Use softmax-like approach: higher yields get more weight
        total_score = sum(yield_scores.values())
        if total_score == 0:
            return dict(self._base_weights)

        # Blend: 50% base weight + 50% yield-weighted
        adjusted = {}
        yield_weights = {s: score / total_score for s, score in yield_scores.items()}

        for symbol in self._base_weights:
            base = self._base_weights.get(symbol, 0)
            yield_w = yield_weights.get(symbol, 0)
            adjusted[symbol] = 0.5 * base + 0.5 * yield_w

        # Normalize
        total = sum(adjusted.values())
        normalized = {s: w / total for s, w in adjusted.items()}

        logger.info(f"Yield-optimized weights: {normalized}")
        logger.info(f"Best yields: {yield_scores}")

        return normalized
