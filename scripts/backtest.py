"""Simple backtesting script for portfolio strategies.

Usage:
    python scripts/backtest.py --strategy target_allocation --days 30

Simulates portfolio behavior using historical price movements.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
from datetime import datetime, timedelta, timezone
from typing import Any

from src.portfolio.analyzer import PortfolioAnalyzer
from src.portfolio.tracker import PortfolioSnapshot, TokenHolding
from src.utils.config import Config, StrategyConfig, TargetAllocationConfig
from src.utils.math_utils import calculate_portfolio_weights, calculate_rebalance_trades


def simulate_price_movement(
    base_prices: dict[str, float],
    volatility: dict[str, float],
    days: int,
    seed: int = 42,
) -> list[dict[str, float]]:
    """Simulate daily price movements using geometric Brownian motion."""
    random.seed(seed)
    prices_history = [dict(base_prices)]

    for _ in range(days):
        new_prices = {}
        for symbol, price in prices_history[-1].items():
            vol = volatility.get(symbol, 0.02)
            daily_return = random.gauss(0.0001, vol / (365**0.5))
            new_prices[symbol] = price * (1 + daily_return)
        prices_history.append(new_prices)

    return prices_history


def run_backtest(
    strategy_name: str,
    days: int,
    initial_portfolio_usd: float = 10000.0,
    rebalance_threshold: float = 0.05,
) -> dict[str, Any]:
    """Run a simple backtest."""
    # Base prices
    base_prices = {
        "ETH": 2500.0,
        "USDC": 1.0,
        "cbETH": 2700.0,
        "DAI": 1.0,
    }

    volatility = {
        "ETH": 0.50,
        "USDC": 0.001,
        "cbETH": 0.45,
        "DAI": 0.001,
    }

    target_weights = {
        "ETH": 0.40,
        "USDC": 0.30,
        "cbETH": 0.20,
        "DAI": 0.10,
    }

    # Initial holdings
    holdings = {
        symbol: initial_portfolio_usd * weight / base_prices[symbol]
        for symbol, weight in target_weights.items()
    }

    # Simulate
    price_history = simulate_price_movement(base_prices, volatility, days)
    analyzer = PortfolioAnalyzer(rebalance_threshold=rebalance_threshold)

    portfolio_values = []
    rebalance_count = 0
    total_traded_usd = 0.0

    for day, prices in enumerate(price_history):
        # Calculate current portfolio value
        current_values = {
            symbol: holdings[symbol] * prices[symbol]
            for symbol in holdings
        }
        total_value = sum(current_values.values())
        weights = calculate_portfolio_weights(current_values)

        portfolio_values.append({
            "day": day,
            "total_value": round(total_value, 2),
            "weights": {k: round(v, 4) for k, v in weights.items()},
        })

        # Check drift and rebalance if needed
        snapshot = PortfolioSnapshot(
            timestamp=datetime.now(timezone.utc),
            wallet_address="0x_backtest",
            total_value_usd=total_value,
            holdings=[],
            weights=weights,
        )

        drift_report = analyzer.check_drift(snapshot, target_weights)

        if drift_report.needs_rebalance:
            # Rebalance: adjust holdings to match targets
            trades = calculate_rebalance_trades(current_values, target_weights)
            for trade in trades:
                total_traded_usd += trade["amount_usd"]

            # Recalculate holdings at target weights
            for symbol in holdings:
                target_value = total_value * target_weights[symbol]
                holdings[symbol] = target_value / prices[symbol]

            rebalance_count += 1

    # Calculate results
    final_value = portfolio_values[-1]["total_value"]
    total_return = (final_value - initial_portfolio_usd) / initial_portfolio_usd

    return {
        "strategy": strategy_name,
        "days": days,
        "initial_value": initial_portfolio_usd,
        "final_value": final_value,
        "total_return_pct": round(total_return * 100, 2),
        "rebalance_count": rebalance_count,
        "total_traded_usd": round(total_traded_usd, 2),
        "max_value": max(p["total_value"] for p in portfolio_values),
        "min_value": min(p["total_value"] for p in portfolio_values),
    }


def main():
    parser = argparse.ArgumentParser(description="Portfolio Strategy Backtest")
    parser.add_argument("--strategy", default="target_allocation")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--initial", type=float, default=10000.0)
    parser.add_argument("--threshold", type=float, default=0.05)

    args = parser.parse_args()

    print(f"\n🧪 Backtesting: {args.strategy}")
    print(f"   Period: {args.days} days")
    print(f"   Initial: ${args.initial:,.2f}")
    print(f"   Rebalance threshold: {args.threshold:.1%}")
    print()

    result = run_backtest(
        strategy_name=args.strategy,
        days=args.days,
        initial_portfolio_usd=args.initial,
        rebalance_threshold=args.threshold,
    )

    print("📊 Results:")
    print(f"   Final value:      ${result['final_value']:>12,.2f}")
    print(f"   Total return:     {result['total_return_pct']:>11.2f}%")
    print(f"   Rebalances:       {result['rebalance_count']:>12}")
    print(f"   Total traded:     ${result['total_traded_usd']:>12,.2f}")
    print(f"   Max value:        ${result['max_value']:>12,.2f}")
    print(f"   Min value:        ${result['min_value']:>12,.2f}")
    print()


if __name__ == "__main__":
    main()
