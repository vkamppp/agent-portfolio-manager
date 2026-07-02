"""Target Allocation Strategy — fixed percentage allocations.

The simplest strategy: maintain fixed target weights for each asset.
Triggers rebalance when any asset drifts beyond the configured threshold.

Example config:
  strategy:
    name: target_allocation
    rebalance_threshold: 0.05
    target_allocation:
      weights:
        ETH: 0.40
        USDC: 0.30
        cbETH: 0.20
        DAI: 0.10
"""

from __future__ import annotations

from typing import Any

from src.portfolio.tracker import PortfolioSnapshot
from src.strategies.base_strategy import BaseStrategy
from src.utils.config import StrategyConfig
from src.utils.logger import get_logger

logger = get_logger("target_alloc")


class TargetAllocationStrategy(BaseStrategy):
    """Fixed target allocation strategy."""

    name = "target_allocation"
    description = "Maintain fixed percentage allocations per asset"

    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self._weights = dict(config.target_allocation.weights)

        # Validate
        total = sum(self._weights.values())
        if not (0.99 <= total <= 1.01):
            raise ValueError(
                f"Target allocation weights must sum to 1.0, got {total:.4f}: "
                f"{self._weights}"
            )

        logger.info(f"Target allocation: {self._weights}")

    async def calculate_target_weights(
        self,
        snapshot: PortfolioSnapshot,
        market_data: dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Return the fixed target weights (ignores market data)."""
        return dict(self._weights)
