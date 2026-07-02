"""Financial math utilities."""

from __future__ import annotations

from decimal import Decimal, getcontext

# Set high precision for financial calculations
getcontext().prec = 36


def wei_to_ether(wei: int) -> Decimal:
    """Convert wei to ether."""
    return Decimal(wei) / Decimal(10**18)


def ether_to_wei(ether: float | Decimal) -> int:
    """Convert ether to wei."""
    return int(Decimal(str(ether)) * Decimal(10**18))


def token_to_raw(amount: float | Decimal, decimals: int) -> int:
    """Convert human-readable token amount to raw (with decimals)."""
    return int(Decimal(str(amount)) * Decimal(10**decimals))


def raw_to_token(raw: int, decimals: int) -> Decimal:
    """Convert raw token amount to human-readable."""
    return Decimal(raw) / Decimal(10**decimals)


def calculate_drift(current_weight: float, target_weight: float) -> float:
    """Calculate the absolute drift between current and target allocation."""
    return abs(current_weight - target_weight)


def calculate_portfolio_weights(
    holdings: dict[str, float],
) -> dict[str, float]:
    """Calculate portfolio weights from USD-valued holdings.

    Args:
        holdings: {asset: usd_value} mapping

    Returns:
        {asset: weight} mapping where weights sum to 1.0
    """
    total = sum(holdings.values())
    if total == 0:
        return {k: 0.0 for k in holdings}
    return {k: v / total for k, v in holdings.items()}


def calculate_rebalance_trades(
    current_values: dict[str, float],
    target_weights: dict[str, float],
    min_trade_usd: float = 10.0,
) -> list[dict[str, float | str]]:
    """Calculate trades needed to rebalance portfolio.

    Returns list of trades: [{"asset": str, "action": "buy"|"sell", "amount_usd": float}]
    """
    total_value = sum(current_values.values())
    if total_value == 0:
        return []

    trades = []
    for asset, target_weight in target_weights.items():
        target_value = total_value * target_weight
        current_value = current_values.get(asset, 0.0)
        diff = target_value - current_value

        if abs(diff) < min_trade_usd:
            continue

        trades.append({
            "asset": asset,
            "action": "buy" if diff > 0 else "sell",
            "amount_usd": abs(diff),
            "current_weight": current_value / total_value if total_value else 0,
            "target_weight": target_weight,
        })

    # Sort: sells first (to free up capital), then buys
    trades.sort(key=lambda t: (0 if t["action"] == "sell" else 1, -t["amount_usd"]))
    return trades


def calculate_slippage(expected_amount: float, actual_amount: float) -> float:
    """Calculate slippage percentage."""
    if expected_amount == 0:
        return 0.0
    return abs(expected_amount - actual_amount) / expected_amount
