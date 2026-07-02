"""Risk Parity Strategy — equal risk contribution from each asset.

Weights positions inversely proportional to their volatility,
ensuring each asset contributes equally to overall portfolio risk.

Uses rolling 30-day volatility from price data.

Example config:
  strategy:
    name: risk_parity
    rebalance_threshold: 0.05
    target_allocation:
      weights:
        ETH: 0.30
        USDC: 0.30
        cbETH: 0.25
        DAI: 0.15
"""

from __future__ import annotations

from typing import Any

from src.portfolio.tracker import PortfolioSnapshot
from src.strategies.base_strategy import BaseStrategy
from src.utils.config import StrategyConfig
from src.utils.logger import get_logger

logger = get_logger("risk_parity")


class RiskParityStrategy(BaseStrategy):
    """Risk parity strategy — inverse volatility weighting."""

    name = "risk_parity"
    description = "Weight positions inversely to volatility for equal risk contribution"

    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self._base_weights = dict(config.target_allocation.weights)

    async def calculate_target_weights(
        self,
        snapshot: PortfolioSnapshot,
        market_data: dict[str, Any] | None = None,
    ) -> dict[str, float]:
        """Calculate risk-parity weights based on asset volatility.

        market_data format:
        {
            "volatility": {
                "ETH": 0.45,    # 45% annualized vol
                "USDC": 0.001,  # ~0% vol (stablecoin)
                "cbETH": 0.40,  # 40% vol
                "DAI": 0.001,   # ~0% vol
            }
        }
        """
        if not market_data or "volatility" not in market_data:
            logger.info("No volatility data, using base weights")
            return dict(self._base_weights)

        vols = market_data["volatility"]

        # Inverse volatility weighting
        inv_vols: dict[str, float] = {}
        for symbol in self._base_weights:
            vol = vols.get(symbol, 0.5)  # Default 50% if unknown
            # Cap stablecoin vol at small value to prevent extreme weights
            vol = max(vol, 0.01)
            inv_vols[symbol] = 1.0 / vol

        # Normalize to sum to 1.0
        total_inv = sum(inv_vols.values())
        if total_inv == 0:
            return dict(self._base_weights)

        weights = {s: iv / total_inv for s, iv in inv_vols.items()}

        # Apply maximum weight constraint (no single asset > 60%)
        max_weight = 0.60
        capped = False
        for s in weights:
            if weights[s] > max_weight:
                weights[s] = max_weight
                capped = True

        if capped:
            # Redistribute excess to other assets proportionally
            remaining = 1.0 - sum(w for w in weights.values() if w >= max_weight)
            uncapped = {s: w for s, w in weights.items() if w < max_weight}
            uncapped_total = sum(uncapped.values())
            if uncapped_total > 0:
                for s in uncapped:
                    weights[s] = (uncapped[s] / uncapped_total) * remaining

        logger.info(f"Risk parity weights: {weights}")
        logger.info(f"Volatilities: {vols}")

        return weights
