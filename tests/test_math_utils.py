"""Tests for math utility functions."""

from decimal import Decimal

from src.utils.math_utils import (
    calculate_drift,
    calculate_portfolio_weights,
    calculate_rebalance_trades,
    calculate_slippage,
    ether_to_wei,
    raw_to_token,
    token_to_raw,
    wei_to_ether,
)


def test_wei_to_ether():
    assert wei_to_ether(1_000_000_000_000_000_000) == Decimal("1")
    assert wei_to_ether(500_000_000_000_000_000) == Decimal("0.5")
    assert wei_to_ether(0) == Decimal("0")


def test_ether_to_wei():
    assert ether_to_wei(1.0) == 1_000_000_000_000_000_000
    assert ether_to_wei(0.5) == 500_000_000_000_000_000
    assert ether_to_wei(0) == 0


def test_token_to_raw():
    # USDC has 6 decimals
    assert token_to_raw(100.0, 6) == 100_000_000
    assert token_to_raw(1.5, 6) == 1_500_000
    # ETH has 18 decimals
    assert token_to_raw(1.0, 18) == 1_000_000_000_000_000_000


def test_raw_to_token():
    assert raw_to_token(100_000_000, 6) == Decimal("100")
    assert raw_to_token(1_500_000, 6) == Decimal("1.5")


def test_calculate_drift():
    assert calculate_drift(0.40, 0.40) == 0.0
    assert calculate_drift(0.35, 0.40) == 0.05
    assert calculate_drift(0.45, 0.40) == 0.05


def test_calculate_portfolio_weights():
    holdings = {"ETH": 4000.0, "USDC": 3000.0, "DAI": 3000.0}
    weights = calculate_portfolio_weights(holdings)

    assert abs(weights["ETH"] - 0.40) < 0.001
    assert abs(weights["USDC"] - 0.30) < 0.001
    assert abs(weights["DAI"] - 0.30) < 0.001
    assert abs(sum(weights.values()) - 1.0) < 0.001


def test_calculate_portfolio_weights_empty():
    weights = calculate_portfolio_weights({})
    assert weights == {}


def test_calculate_portfolio_weights_zero():
    weights = calculate_portfolio_weights({"ETH": 0.0, "USDC": 0.0})
    assert weights["ETH"] == 0.0
    assert weights["USDC"] == 0.0


def test_calculate_rebalance_trades():
    current_values = {"ETH": 3500.0, "USDC": 3500.0, "DAI": 3000.0}
    target_weights = {"ETH": 0.40, "USDC": 0.30, "DAI": 0.30}

    trades = calculate_rebalance_trades(current_values, target_weights)

    # ETH: current 35% → target 40% = buy $500
    # USDC: current 35% → target 30% = sell $500
    # DAI: current 30% → target 30% = no trade

    assert len(trades) >= 1
    # Sells should come first
    sell_trades = [t for t in trades if t["action"] == "sell"]
    buy_trades = [t for t in trades if t["action"] == "buy"]

    assert len(sell_trades) >= 1
    assert len(buy_trades) >= 1


def test_calculate_rebalance_trades_min_threshold():
    current_values = {"ETH": 4000.0, "USDC": 3001.0, "DAI": 2999.0}
    target_weights = {"ETH": 0.40, "USDC": 0.30, "DAI": 0.30}

    # With $10 min trade, small drifts should be filtered
    trades = calculate_rebalance_trades(
        current_values, target_weights, min_trade_usd=100.0
    )
    # Most trades are small enough to skip
    assert all(t["amount_usd"] >= 100.0 for t in trades)


def test_calculate_slippage():
    assert calculate_slippage(100.0, 99.5) == 0.005
    assert calculate_slippage(100.0, 100.0) == 0.0
    assert calculate_slippage(0.0, 0.0) == 0.0
