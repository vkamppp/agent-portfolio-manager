"""Base strategy interface for portfolio management."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.portfolio.tracker import PortfolioSnapshot
from src.utils.config import StrategyConfig


class BaseStrategy(ABC):
    """Abstract base class for portfolio strategies.

    Strategies determine target portfolio weights based on
    various criteria (fixed allocation, yield optimization, risk parity, etc.)
    """

    name: str = "base"
    description: str = "Base strategy interface"

    def __init__(self, config: StrategyConfig):
        self.config = config

    @abstractmethod
    async def calculate_target_weights(
        self,
        snapshot: PortfolioSnapshot,
        market_data: dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Calculate target portfolio weights.

        Args:
            snapshot: Current portfolio state
            market_data: Optional market data (yields, volatility, etc.)

        Returns:
            {symbol: weight} mapping where weights sum to 1.0
        """
        ...

    def validate_weights(self, weights: dict[str, float]) -> bool:
        """Validate that weights sum to approximately 1.0."""
        total = sum(weights.values())
        return 0.99 <= total <= 1.01
