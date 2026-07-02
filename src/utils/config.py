"""Configuration management for the portfolio agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    check_interval_seconds: int = Field(default=300, description="Interval between portfolio checks")
    dry_run: bool = Field(default=False, description="Simulate without executing")
    mcp_mode: bool = Field(default=False, description="Run as MCP server")


class TargetAllocationConfig(BaseModel):
    """Per-asset target weights (must sum to 1.0)."""
    weights: dict[str, float] = Field(default_factory=lambda: {
        "ETH": 0.40, "USDC": 0.30, "cbETH": 0.20, "DAI": 0.10
    })


class StrategyConfig(BaseModel):
    name: str = Field(default="target_allocation")
    rebalance_threshold: float = Field(default=0.05, description="Drift % that triggers rebalance")
    min_trade_usd: float = Field(default=10.0, description="Minimum trade size in USD")
    target_allocation: TargetAllocationConfig = Field(default_factory=TargetAllocationConfig)


class RiskConfig(BaseModel):
    max_slippage: float = Field(default=0.005, description="Max slippage (0.5%)")
    max_gas_price_gwei: float = Field(default=5.0, description="Skip if gas exceeds this")
    max_single_trade_usd: float = Field(default=10_000.0, description="Max single trade size")
    circuit_breaker_loss_pct: float = Field(default=0.10, description="Halt on 10% portfolio drop")


class ProtocolAddresses(BaseModel):
    aerodrome_router: str = "0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43"
    uniswap_v3_router: str = "0x2626664c2603336E57B271c5C0b26F421741e481"
    uniswap_v3_quoter: str = "0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a"
    morpho_blue: str = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
    moonwell_comptroller: str = "0xfBb21d0380bEE3312B33c4353c8936a0F13EF26C"


class ProtocolConfig(BaseModel):
    rpc_url: str = Field(default_factory=lambda: os.environ.get("BASE_RPC_URL", "https://mainnet.base.org"))
    chain_id: int = 8453
    addresses: ProtocolAddresses = Field(default_factory=ProtocolAddresses)


class PortfolioConfig(BaseModel):
    wallet_address: str = Field(default="", description="Base Account wallet address")
    chain: str = Field(default="base")


class Config(BaseModel):
    """Root configuration."""
    agent: AgentConfig = Field(default_factory=AgentConfig)
    portfolio: PortfolioConfig = Field(default_factory=PortfolioConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    protocols: ProtocolConfig = Field(default_factory=ProtocolConfig)


def load_config(path: str | Path | None = None) -> Config:
    """Load config from YAML file, with env var overrides."""
    if path is None:
        path = os.environ.get("CONFIG_PATH", "config/default.yaml")

    path = Path(path)
    if path.exists():
        with open(path) as f:
            raw = yaml.safe_load(f) or {}
    else:
        raw = {}

    # Flatten nested YAML into Config model
    return Config(**raw)
