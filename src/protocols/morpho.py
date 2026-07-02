"""Morpho Blue lending integration for Base.

Morpho Blue is a permissionless lending protocol that enables the creation
of isolated lending markets with any collateral/loan asset pair.

Morpho Blue: 0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.protocols.base_client import BaseClient
from src.utils.logger import get_logger

logger = get_logger("morpho")

MORPHO_ADDRESS = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"


@dataclass
class MorphoMarket:
    """Represents a Morpho Blue lending market."""
    market_id: str
    loan_token: str
    collateral_token: str
    oracle: str
    irm: str  # Interest rate model
    lltv: int  # Liquidation LTV (in 1e18)


@dataclass
class MarketPosition:
    """A user's position in a Morpho market."""
    market_id: str
    supply_shares: int
    borrow_shares: int
    collateral: int


class MorphoProtocol:
    """Interface to Morpho Blue on Base."""

    def __init__(self, client: BaseClient):
        self.client = client
        self.address = MORPHO_ADDRESS

    def build_supply_calldata(
        self,
        market_id: str,
        assets: int,
        shares: int,
        on_behalf_of: str,
        data: str = "0x",
    ) -> dict[str, Any]:
        """Build calldata for Morpho supply.

        Function: supply(MarketParams, uint256 assets, uint256 shares, address onBehalfOf, bytes data)
        Selector: 0xa99aad89
        """
        return {
            "protocol": "morpho_blue",
            "function": "supply",
            "selector": "0xa99aad89",
            "params": {
                "marketId": market_id,
                "assets": str(assets),
                "shares": str(shares),
                "onBehalfOf": on_behalf_of,
                "data": data,
            },
            "target": self.address,
        }

    def build_withdraw_calldata(
        self,
        market_id: str,
        assets: int,
        shares: int,
        on_behalf_of: str,
        receiver: str,
    ) -> dict[str, Any]:
        """Build calldata for Morpho withdraw.

        Function: withdraw(MarketParams, uint256 assets, uint256 shares, address onBehalfOf, address receiver)
        Selector: 0x5c2bea49
        """
        return {
            "protocol": "morpho_blue",
            "function": "withdraw",
            "selector": "0x5c2bea49",
            "params": {
                "marketId": market_id,
                "assets": str(assets),
                "shares": str(shares),
                "onBehalfOf": on_behalf_of,
                "receiver": receiver,
            },
            "target": self.address,
        }

    def build_supply_collateral_calldata(
        self,
        market_id: str,
        assets: int,
        on_behalf_of: str,
        data: str = "0x",
    ) -> dict[str, Any]:
        """Build calldata for Morpho supplyCollateral."""
        return {
            "protocol": "morpho_blue",
            "function": "supplyCollateral",
            "selector": "0x238d6579",
            "params": {
                "marketId": market_id,
                "assets": str(assets),
                "onBehalfOf": on_behalf_of,
                "data": data,
            },
            "target": self.address,
        }

    async def get_market_info(self, market_id: str) -> dict[str, Any]:
        """Get market info including total supply, borrow, and rates.

        In production, this would decode the response from:
        - totalSupplyAssets(Id) 
        - totalBorrowAssets(Id)
        - totalSupplyShares(Id)
        - totalBorrowShares(Id)
        """
        logger.info(f"Fetching Morpho market info for {market_id}")
        return {
            "market_id": market_id,
            "total_supply": 0,
            "total_borrow": 0,
            "utilization": 0.0,
            "supply_apy": 0.0,
            "borrow_apy": 0.0,
        }

    async def get_position(self, market_id: str, user: str) -> MarketPosition:
        """Get user's position in a Morpho market."""
        logger.info(f"Fetching Morpho position for {user} in {market_id}")
        return MarketPosition(
            market_id=market_id,
            supply_shares=0,
            borrow_shares=0,
            collateral=0,
        )
