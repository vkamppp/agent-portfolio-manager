"""Rebalance execution engine.

Calculates required trades and builds Base MCP send_calls payloads
for user approval through Base Account.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.portfolio.analyzer import DriftReport
from src.portfolio.tracker import PortfolioSnapshot
from src.protocols.base_client import BaseClient, TOKEN_REGISTRY
from src.utils.config import RiskConfig
from src.utils.logger import get_logger
from src.utils.math_utils import calculate_rebalance_trades, token_to_raw

logger = get_logger("rebalancer")


@dataclass
class RebalancePlan:
    """A plan for rebalancing the portfolio."""
    trades: list[dict[str, Any]]
    total_buy_usd: float
    total_sell_usd: float
    estimated_gas_cost_usd: float
    send_calls_payload: dict[str, Any] | None
    dry_run: bool
    risk_checks_passed: bool
    risk_warnings: list[str]


class Rebalancer:
    """Calculates and executes portfolio rebalances via Base MCP."""

    def __init__(
        self,
        client: BaseClient,
        risk_config: RiskConfig,
        dry_run: bool = False,
    ):
        self.client = client
        self.risk = risk_config
        self.dry_run = dry_run

    async def plan_rebalance(
        self,
        snapshot: PortfolioSnapshot,
        drift_report: DriftReport,
        target_weights: dict[str, float],
    ) -> RebalancePlan:
        """Create a rebalance plan with risk checks.

        Does NOT execute — returns a plan for review.
        Execution happens through Base MCP's send_calls with user approval.
        """
        # Calculate required trades
        current_values = {h.symbol: h.value_usd for h in snapshot.holdings}
        trades = calculate_rebalance_trades(
            current_values, target_weights, min_trade_usd=10.0
        )

        total_buy = sum(t["amount_usd"] for t in trades if t["action"] == "buy")
        total_sell = sum(t["amount_usd"] for t in trades if t["action"] == "sell")

        # Risk checks
        warnings: list[str] = []
        risk_passed = True

        # Check gas price
        try:
            gas_price = await self.client.get_gas_price()
            gas_gwei = gas_price / 1e9
            if gas_gwei > self.risk.max_gas_price_gwei:
                warnings.append(
                    f"Gas price ({gas_gwei:.1f} gwei) exceeds limit "
                    f"({self.risk.max_gas_price_gwei} gwei)"
                )
                risk_passed = False
        except Exception as e:
            warnings.append(f"Could not check gas price: {e}")

        # Check individual trade sizes
        for trade in trades:
            if trade["amount_usd"] > self.risk.max_single_trade_usd:
                warnings.append(
                    f"Trade {trade['asset']} ${trade['amount_usd']:.2f} exceeds "
                    f"max trade size ${self.risk.max_single_trade_usd:.2f}"
                )
                risk_passed = False

        # Circuit breaker: check portfolio value hasn't dropped too much
        # (Would compare against a baseline — simplified here)

        # Build send_calls payload if risk checks pass
        send_calls_payload = None
        if risk_passed and not self.dry_run:
            send_calls_payload = self._build_send_calls(trades, snapshot)

        plan = RebalancePlan(
            trades=trades,
            total_buy_usd=round(total_buy, 2),
            total_sell_usd=round(total_sell, 2),
            estimated_gas_cost_usd=0.0,  # Would estimate from gas price
            send_calls_payload=send_calls_payload,
            dry_run=self.dry_run,
            risk_checks_passed=risk_passed,
            risk_warnings=warnings,
        )

        logger.info(
            f"Rebalance plan: {len(trades)} trades, "
            f"sell ${total_sell:.2f}, buy ${total_buy:.2f}, "
            f"risk_passed={risk_passed}, dry_run={self.dry_run}"
        )

        if warnings:
            for w in warnings:
                logger.warning(f"  ⚠️  {w}")

        return plan

    def _build_send_calls(
        self, trades: list[dict[str, Any]], snapshot: PortfolioSnapshot
    ) -> dict[str, Any]:
        """Build a Base MCP send_calls payload from trades.

        The payload will be sent to Base MCP for execution.
        Every write action requires user approval in Base Account.

        Flow:
        1. Agent builds unsigned calldata (this method)
        2. send_calls sends to Base MCP
        3. User reviews and approves in Base Account
        4. Transaction is executed on Base
        """
        calls = []
        wallet = snapshot.wallet_address

        for trade in trades:
            symbol = trade["asset"]
            token_info = TOKEN_REGISTRY.get(symbol)
            if not token_info:
                logger.warning(f"Skipping unknown token: {symbol}")
                continue

            # For sells: swap token -> USDC via Uniswap/Aerodrome
            # For buys: swap USDC -> token via Uniswap/Aerodrome
            # This is a simplified representation — actual implementation
            # would use Base MCP's swap tool or build DEX calldata

            if trade["action"] == "sell":
                logger.info(
                    f"  SELL {symbol}: ${trade['amount_usd']:.2f} "
                    f"({trade['current_weight']:.2%} → {trade['target_weight']:.2%})"
                )
            else:
                logger.info(
                    f"  BUY {symbol}: ${trade['amount_usd']:.2f} "
                    f"({trade['current_weight']:.2%} → {trade['target_weight']:.2%})"
                )

            # In practice, use Base MCP's swap tool:
            # swap(fromAsset=symbol, toAsset="USDC", amount=..., chain="base")
            calls.append({
                "action": trade["action"],
                "asset": symbol,
                "amount_usd": trade["amount_usd"],
                "via": "base_mcp_swap",
                "note": "Execute via Base MCP swap tool with user approval",
            })

        return {
            "method": "base_mcp_swap_sequence",
            "chain": "base",
            "wallet": wallet,
            "calls": calls,
            "requires_approval": True,
        }
