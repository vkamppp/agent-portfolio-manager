"""Portfolio drift detection and analytics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.portfolio.tracker import PortfolioSnapshot
from src.utils.logger import get_logger
from src.utils.math_utils import calculate_drift

logger = get_logger("analyzer")


@dataclass
class DriftReport:
    """Report on portfolio drift from target allocations."""
    total_value_usd: float
    max_drift: float
    needs_rebalance: bool
    drifts: dict[str, dict[str, float]]
    # Each drift: {"current": 0.35, "target": 0.40, "drift": 0.05, "value_diff": 50.0}


@dataclass
class PerformanceMetrics:
    """Portfolio performance over a time period."""
    start_value_usd: float
    end_value_usd: float
    pnl_usd: float
    pnl_pct: float
    num_snapshots: int


class PortfolioAnalyzer:
    """Analyzes portfolio state and detects drift."""

    def __init__(self, rebalance_threshold: float = 0.05):
        self.rebalance_threshold = rebalance_threshold

    def check_drift(
        self,
        snapshot: PortfolioSnapshot,
        target_weights: dict[str, float],
    ) -> DriftReport:
        """Check if portfolio has drifted beyond the rebalance threshold.

        Args:
            snapshot: Current portfolio state
            target_weights: {symbol: weight} target allocation

        Returns:
            DriftReport with per-asset drift analysis
        """
        drifts: dict[str, dict[str, float]] = {}
        max_drift = 0.0

        for symbol, target_weight in target_weights.items():
            current_weight = snapshot.weights.get(symbol, 0.0)
            drift = calculate_drift(current_weight, target_weight)
            value_diff = (target_weight - current_weight) * snapshot.total_value_usd

            drifts[symbol] = {
                "current": round(current_weight, 4),
                "target": round(target_weight, 4),
                "drift": round(drift, 4),
                "value_diff_usd": round(value_diff, 2),
            }

            max_drift = max(max_drift, drift)

        # Also check for tokens held but not in target (should be 0%)
        for symbol in snapshot.weights:
            if symbol not in target_weights and snapshot.weights[symbol] > 0.01:
                drift = snapshot.weights[symbol]
                drifts[symbol] = {
                    "current": round(snapshot.weights[symbol], 4),
                    "target": 0.0,
                    "drift": round(drift, 4),
                    "value_diff_usd": round(-snapshot.weights[symbol] * snapshot.total_value_usd, 2),
                }
                max_drift = max(max_drift, drift)

        needs_rebalance = max_drift >= self.rebalance_threshold

        report = DriftReport(
            total_value_usd=snapshot.total_value_usd,
            max_drift=round(max_drift, 4),
            needs_rebalance=needs_rebalance,
            drifts=drifts,
        )

        if needs_rebalance:
            logger.info(
                f"⚠️  Rebalance needed! Max drift: {max_drift:.2%} "
                f"(threshold: {self.rebalance_threshold:.2%})"
            )
        else:
            logger.info(
                f"✅ Portfolio within tolerance. Max drift: {max_drift:.2%} "
                f"(threshold: {self.rebalance_threshold:.2%})"
            )

        return report

    def calculate_performance(
        self, snapshots: list[PortfolioSnapshot]
    ) -> PerformanceMetrics | None:
        """Calculate portfolio performance over historical snapshots."""
        if len(snapshots) < 2:
            return None

        start = snapshots[0]
        end = snapshots[-1]
        pnl = end.total_value_usd - start.total_value_usd
        pnl_pct = pnl / start.total_value_usd if start.total_value_usd > 0 else 0

        return PerformanceMetrics(
            start_value_usd=start.total_value_usd,
            end_value_usd=end.total_value_usd,
            pnl_usd=round(pnl, 2),
            pnl_pct=round(pnl_pct, 4),
            num_snapshots=len(snapshots),
        )
