"""Tests for portfolio analyzer."""

import pytest
from datetime import datetime, timezone

from src.portfolio.analyzer import PortfolioAnalyzer
from src.portfolio.tracker import PortfolioSnapshot, TokenHolding


def make_snapshot(weights: dict[str, float], total: float = 10000.0) -> PortfolioSnapshot:
    """Create a test snapshot."""
    holdings = []
    for symbol, weight in weights.items():
        value = total * weight
        holdings.append(
            TokenHolding(
                symbol=symbol,
                address="0x" + "0" * 40,
                balance_raw=0,
                decimals=18,
                balance=0.0,
                price_usd=0.0,
                value_usd=value,
                weight=weight,
            )
        )

    return PortfolioSnapshot(
        timestamp=datetime.now(timezone.utc),
        wallet_address="0x" + "1" * 40,
        total_value_usd=total,
        holdings=holdings,
        weights=weights,
    )


def test_no_drift():
    analyzer = PortfolioAnalyzer(rebalance_threshold=0.05)
    snapshot = make_snapshot({"ETH": 0.40, "USDC": 0.30, "DAI": 0.30})
    target = {"ETH": 0.40, "USDC": 0.30, "DAI": 0.30}

    report = analyzer.check_drift(snapshot, target)

    assert report.needs_rebalance is False
    assert report.max_drift == 0.0


def test_small_drift_no_rebalance():
    analyzer = PortfolioAnalyzer(rebalance_threshold=0.05)
    snapshot = make_snapshot({"ETH": 0.42, "USDC": 0.29, "DAI": 0.29})
    target = {"ETH": 0.40, "USDC": 0.30, "DAI": 0.30}

    report = analyzer.check_drift(snapshot, target)

    assert report.needs_rebalance is False
    assert report.max_drift < 0.05


def test_large_drift_triggers_rebalance():
    analyzer = PortfolioAnalyzer(rebalance_threshold=0.05)
    snapshot = make_snapshot({"ETH": 0.50, "USDC": 0.25, "DAI": 0.25})
    target = {"ETH": 0.40, "USDC": 0.30, "DAI": 0.30}

    report = analyzer.check_drift(snapshot, target)

    assert report.needs_rebalance is True
    assert report.max_drift >= 0.05
    assert report.drifts["ETH"]["drift"] == 0.10


def test_performance_calculation():
    analyzer = PortfolioAnalyzer()
    
    snapshots = [
        make_snapshot({"ETH": 0.40, "USDC": 0.60}, total=10000.0),
        make_snapshot({"ETH": 0.45, "USDC": 0.55}, total=11000.0),
    ]

    perf = analyzer.calculate_performance(snapshots)

    assert perf is not None
    assert perf.pnl_usd == 1000.0
    assert perf.pnl_pct == 0.10


def test_performance_needs_two_snapshots():
    analyzer = PortfolioAnalyzer()
    assert analyzer.calculate_performance([]) is None
    assert analyzer.calculate_performance([make_snapshot({"ETH": 1.0})]) is None
