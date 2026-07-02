"""Tests for portfolio strategies."""

import pytest
from datetime import datetime, timezone

from src.portfolio.tracker import PortfolioSnapshot, TokenHolding
from src.strategies.target_alloc import TargetAllocationStrategy
from src.strategies.yield_optimized import YieldOptimizedStrategy
from src.strategies.risk_parity import RiskParityStrategy
from src.utils.config import StrategyConfig, TargetAllocationConfig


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


def make_config(weights: dict[str, float] | None = None) -> StrategyConfig:
    """Create a test strategy config."""
    w = weights or {"ETH": 0.40, "USDC": 0.30, "cbETH": 0.20, "DAI": 0.10}
    return StrategyConfig(
        name="test",
        rebalance_threshold=0.05,
        target_allocation=TargetAllocationConfig(weights=w),
    )


@pytest.mark.asyncio
async def test_target_allocation_returns_fixed_weights():
    config = make_config()
    strategy = TargetAllocationStrategy(config)
    snapshot = make_snapshot({"ETH": 0.35, "USDC": 0.35, "cbETH": 0.20, "DAI": 0.10})

    weights = await strategy.calculate_target_weights(snapshot)

    assert weights == {"ETH": 0.40, "USDC": 0.30, "cbETH": 0.20, "DAI": 0.10}


@pytest.mark.asyncio
async def test_target_allocation_ignores_market_data():
    config = make_config()
    strategy = TargetAllocationStrategy(config)
    snapshot = make_snapshot({"ETH": 0.35, "USDC": 0.35, "cbETH": 0.20, "DAI": 0.10})

    weights = await strategy.calculate_target_weights(
        snapshot, market_data={"yields": {"ETH": {"moonwell": 5.0}}}
    )

    # Should still return fixed weights
    assert weights["ETH"] == 0.40


def test_target_allocation_validates_weights():
    bad_config = make_config({"ETH": 0.50, "USDC": 0.30})  # Sums to 0.80
    with pytest.raises(ValueError, match="must sum to 1.0"):
        TargetAllocationStrategy(bad_config)


@pytest.mark.asyncio
async def test_yield_optimized_without_data_uses_base():
    config = make_config({"USDC": 0.50, "ETH": 0.30, "cbETH": 0.20})
    strategy = YieldOptimizedStrategy(config)
    snapshot = make_snapshot({"USDC": 0.50, "ETH": 0.30, "cbETH": 0.20})

    weights = await strategy.calculate_target_weights(snapshot)
    assert abs(sum(weights.values()) - 1.0) < 0.01


@pytest.mark.asyncio
async def test_yield_optimized_with_data_adjusts():
    config = make_config({"USDC": 0.50, "ETH": 0.30, "cbETH": 0.20})
    strategy = YieldOptimizedStrategy(config)
    snapshot = make_snapshot({"USDC": 0.50, "ETH": 0.30, "cbETH": 0.20})

    market_data = {
        "yields": {
            "USDC": {"moonwell": 3.0, "morpho": 4.0},
            "ETH": {"moonwell": 2.0, "morpho": 2.5},
            "cbETH": {"moonwell": 1.0, "morpho": 1.5},
        }
    }

    weights = await strategy.calculate_target_weights(snapshot, market_data)

    # Weights should sum to 1.0
    assert abs(sum(weights.values()) - 1.0) < 0.01

    # USDC should have higher weight due to best yield
    assert weights["USDC"] > weights["cbETH"]


@pytest.mark.asyncio
async def test_risk_parity_without_data_uses_base():
    config = make_config({"ETH": 0.30, "USDC": 0.30, "cbETH": 0.25, "DAI": 0.15})
    strategy = RiskParityStrategy(config)
    snapshot = make_snapshot({"ETH": 0.30, "USDC": 0.30, "cbETH": 0.25, "DAI": 0.15})

    weights = await strategy.calculate_target_weights(snapshot)
    assert weights == {"ETH": 0.30, "USDC": 0.30, "cbETH": 0.25, "DAI": 0.15}


@pytest.mark.asyncio
async def test_risk_parity_favors_low_vol():
    config = make_config({"ETH": 0.30, "USDC": 0.30, "cbETH": 0.25, "DAI": 0.15})
    strategy = RiskParityStrategy(config)
    snapshot = make_snapshot({"ETH": 0.30, "USDC": 0.30, "cbETH": 0.25, "DAI": 0.15})

    market_data = {
        "volatility": {
            "ETH": 0.50,     # High vol
            "USDC": 0.01,    # Very low vol
            "cbETH": 0.45,   # High vol
            "DAI": 0.01,     # Very low vol
        }
    }

    weights = await strategy.calculate_target_weights(snapshot, market_data)

    # Stablecoins should get higher weight due to lower volatility
    assert weights["USDC"] > weights["ETH"]
    assert weights["DAI"] > weights["cbETH"]
    assert abs(sum(weights.values()) - 1.0) < 0.01
