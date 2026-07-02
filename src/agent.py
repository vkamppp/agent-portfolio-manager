"""Main agent loop & orchestrator.

The Portfolio Agent runs in a loop:
1. Fetch portfolio snapshot (on-chain balances + prices)
2. Analyze drift from target allocation
3. If drift exceeds threshold, plan a rebalance
4. Execute rebalance via Base MCP send_calls (requires user approval)

Can also run as an MCP server for integration with AI assistants.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from src.portfolio.analyzer import PortfolioAnalyzer
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.tracker import PortfolioTracker
from src.protocols.base_client import BaseClient
from src.protocols.price_feed import PriceFeed
from src.strategies.base_strategy import BaseStrategy
from src.strategies.risk_parity import RiskParityStrategy
from src.strategies.target_alloc import TargetAllocationStrategy
from src.strategies.yield_optimized import YieldOptimizedStrategy
from src.utils.config import Config, load_config
from src.utils.logger import get_logger

logger = get_logger("agent")

STRATEGIES: dict[str, type[BaseStrategy]] = {
    "target_allocation": TargetAllocationStrategy,
    "yield_optimized": YieldOptimizedStrategy,
    "risk_parity": RiskParityStrategy,
}


class PortfolioAgent:
    """Main portfolio management agent."""

    def __init__(self, config: Config):
        self.config = config

        # Initialize components
        self.client = BaseClient(
            rpc_url=config.protocols.rpc_url,
            chain_id=config.protocols.chain_id,
        )
        self.price_feed = PriceFeed()
        self.tracker = PortfolioTracker(
            client=self.client,
            price_feed=self.price_feed,
            tracked_tokens=list(config.strategy.target_allocation.weights.keys()),
        )
        self.analyzer = PortfolioAnalyzer(
            rebalance_threshold=config.strategy.rebalance_threshold,
        )
        self.rebalancer = Rebalancer(
            client=self.client,
            risk_config=config.risk,
            dry_run=config.agent.dry_run,
        )

        # Load strategy
        strategy_name = config.strategy.name
        if strategy_name not in STRATEGIES:
            raise ValueError(
                f"Unknown strategy: {strategy_name}. "
                f"Available: {list(STRATEGIES.keys())}"
            )
        self.strategy = STRATEGIES[strategy_name](config.strategy)

        logger.info(
            f"Agent initialized: strategy={strategy_name}, "
            f"wallet={config.portfolio.wallet_address or '(not set)'}, "
            f"dry_run={config.agent.dry_run}, "
            f"interval={config.agent.check_interval_seconds}s"
        )

    async def check_and_rebalance(self) -> dict[str, Any]:
        """Run a single check-and-rebalance cycle.

        Returns a summary dict of what happened.
        """
        wallet = self.config.portfolio.wallet_address
        if not wallet:
            return {"error": "No wallet address configured"}

        # 1. Take portfolio snapshot
        logger.info("📸 Taking portfolio snapshot...")
        snapshot = await self.tracker.get_snapshot(wallet)

        if snapshot.total_value_usd == 0:
            logger.warning("Portfolio value is $0 — nothing to rebalance")
            return {
                "status": "empty_portfolio",
                "total_value_usd": 0,
            }

        # 2. Calculate target weights
        target_weights = await self.strategy.calculate_target_weights(snapshot)
        logger.info(f"🎯 Target weights: {target_weights}")

        # 3. Check drift
        drift_report = self.analyzer.check_drift(snapshot, target_weights)

        result: dict[str, Any] = {
            "status": "checked",
            "total_value_usd": round(snapshot.total_value_usd, 2),
            "max_drift": drift_report.max_drift,
            "needs_rebalance": drift_report.needs_rebalance,
            "drifts": drift_report.drifts,
        }

        # 4. If drift exceeds threshold, plan rebalance
        if drift_report.needs_rebalance:
            logger.info("🔄 Planning rebalance...")
            plan = await self.rebalancer.plan_rebalance(
                snapshot, drift_report, target_weights
            )

            result.update({
                "status": "rebalance_planned",
                "trades": plan.trades,
                "total_buy_usd": plan.total_buy_usd,
                "total_sell_usd": plan.total_sell_usd,
                "risk_passed": plan.risk_checks_passed,
                "risk_warnings": plan.risk_warnings,
                "dry_run": plan.dry_run,
            })

            if plan.send_calls_payload:
                result["send_calls_payload"] = plan.send_calls_payload
                logger.info(
                    "📤 send_calls payload ready — "
                    "submit to Base MCP for user approval"
                )
            elif plan.dry_run:
                logger.info("🧪 Dry run — no transactions will be sent")
            else:
                logger.warning(
                    "⚠️  Risk checks failed — rebalance NOT executed"
                )
        else:
            logger.info("✅ Portfolio is balanced — no action needed")

        return result

    async def run_loop(self) -> None:
        """Run the agent in a continuous monitoring loop."""
        logger.info(
            f"🚀 Starting portfolio agent loop "
            f"(every {self.config.agent.check_interval_seconds}s)"
        )

        while True:
            try:
                result = await self.check_and_rebalance()
                logger.info(f"Cycle result: {json.dumps(result, indent=2, default=str)}")
            except Exception as e:
                logger.error(f"Error in agent cycle: {e}", exc_info=True)

            await asyncio.sleep(self.config.agent.check_interval_seconds)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Base Portfolio Agent")
    parser.add_argument(
        "--config", "-c",
        type=str,
        default="config/default.yaml",
        help="Path to config file",
    )
    parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        help="Run in dry-run mode (no real transactions)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single check and exit",
    )
    parser.add_argument(
        "--mcp-mode",
        action="store_true",
        help="Run as MCP server (for Base MCP custom plugin mode)",
    )
    parser.add_argument(
        "--wallet",
        type=str,
        default=None,
        help="Override wallet address",
    )

    args = parser.parse_args()

    # Load config
    config = load_config(args.config)

    if args.dry_run:
        config.agent.dry_run = True
    if args.wallet:
        config.portfolio.wallet_address = args.wallet
    if args.mcp_mode:
        config.agent.mcp_mode = True

    agent = PortfolioAgent(config)

    if args.once:
        result = await agent.check_and_rebalance()
        print(json.dumps(result, indent=2, default=str))
    else:
        await agent.run_loop()


if __name__ == "__main__":
    asyncio.run(main())
