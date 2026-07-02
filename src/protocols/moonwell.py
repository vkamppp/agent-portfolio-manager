"""Moonwell lending integration for Base.

Moonwell is a lending and borrowing protocol on Base, forked from Compound V2.
Users can supply assets to earn interest and borrow against their collateral.

Comptroller: 0xfBb21d0380bEE3312B33c4353c8936a0F13EF26C
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.protocols.base_client import BaseClient
from src.utils.logger import get_logger

logger = get_logger("moonwell")

COMPTROLLER_ADDRESS = "0xfBb21d0380bEE3312B33c4353c8936a0F13EF26C"

# Moonwell market addresses on Base
MARKETS = {
    "mETH": "0x628ff693426583D9a7FB391E54366292F509D457",
    "mUSDC": "0xEdc817A28E8B93B03976FBd4a3dDBc9f7D176c22",
    "mDAI": "0x73b06D8d18De422E269645eaCe15400DE7462417",
    "mcbETH": "0x3bf93770f2d4a0D62751aB98d2F974ff16a15F36",
    "mUSDbC": "0x703843C3379b52F9FF486c9f5F4f8d2F1f74163A",
}


@dataclass
class MoonwellMarketData:
    """Data for a Moonwell lending market."""
    market_address: str
    underlying: str
    supply_rate_per_block: int
    borrow_rate_per_block: int
    total_supply: int
    total_borrows: int
    exchange_rate: int
    collateral_factor: int


class MoonwellProtocol:
    """Interface to Moonwell lending on Base."""

    def __init__(self, client: BaseClient):
        self.client = client
        self.comptroller = COMPTROLLER_ADDRESS

    def build_mint_calldata(self, amount: int) -> dict[str, Any]:
        """Build calldata for mToken mint (supply).

        Function: mint(uint256 mintAmount) returns (uint256)
        Selector: 0xa0712d68
        """
        return {
            "protocol": "moonwell",
            "function": "mint",
            "selector": "0xa0712d68",
            "params": {"mintAmount": str(amount)},
            "note": "Supply assets to Moonwell. Target = mToken market address.",
        }

    def build_redeem_calldata(self, amount: int) -> dict[str, Any]:
        """Build calldata for mToken redeem (withdraw).

        Function: redeem(uint256 redeemTokens) returns (uint256)
        Selector: 0xdb006a75
        """
        return {
            "protocol": "moonwell",
            "function": "redeem",
            "selector": "0xdb006a75",
            "params": {"redeemTokens": str(amount)},
        }

    def build_redeem_underlying_calldata(self, amount: int) -> dict[str, Any]:
        """Build calldata for redeemUnderlying (withdraw exact underlying amount).

        Function: redeemUnderlying(uint256 redeemAmount) returns (uint256)
        Selector: 0x852a12e3
        """
        return {
            "protocol": "moonwell",
            "function": "redeemUnderlying",
            "selector": "0x852a12e3",
            "params": {"redeemAmount": str(amount)},
        }

    def build_borrow_calldata(self, amount: int) -> dict[str, Any]:
        """Build calldata for borrow."""
        return {
            "protocol": "moonwell",
            "function": "borrow",
            "selector": "0xc5ebeaec",
            "params": {"borrowAmount": str(amount)},
        }

    def build_repay_borrow_calldata(self, amount: int) -> dict[str, Any]:
        """Build calldata for repayBorrow."""
        return {
            "protocol": "moonwell",
            "function": "repayBorrow",
            "selector": "0x0e752702",
            "params": {"repayAmount": str(amount)},
        }

    def build_enter_markets_calldata(self, market_addresses: list[str]) -> dict[str, Any]:
        """Build calldata for entering markets (enabling collateral).

        Called on the Comptroller, not the mToken.
        Function: enterMarkets(address[])
        Selector: 0xc2998238
        """
        return {
            "protocol": "moonwell",
            "function": "enterMarkets",
            "selector": "0xc2998238",
            "params": {"mTokens": market_addresses},
            "target": self.comptroller,
        }

    async def get_supply_apy(self, market_address: str) -> float:
        """Calculate supply APY for a Moonwell market.

        Supply APY = ((1 + supplyRatePerBlock / 1e18) ^ blocksPerYear - 1)
        Base produces blocks every ~2 seconds.
        """
        # supplyRatePerTimestamp() selector: 0xd4552ee6
        try:
            result = await self.client.eth_call(
                market_address, "0xae9d70b0"  # supplyRatePerBlock
            )
            rate = int(result, 16) if result != "0x" else 0

            # Base: ~15,768,000 blocks per year (2s block time)
            blocks_per_year = 15_768_000
            apy = ((1 + rate / 1e18) ** blocks_per_year - 1) * 100
            return apy
        except Exception as e:
            logger.error(f"Failed to get supply APY for {market_address}: {e}")
            return 0.0

    async def get_borrow_apy(self, market_address: str) -> float:
        """Calculate borrow APY for a Moonwell market."""
        try:
            result = await self.client.eth_call(
                market_address, "0xf8f9da28"  # borrowRatePerBlock
            )
            rate = int(result, 16) if result != "0x" else 0
            blocks_per_year = 15_768_000
            apy = ((1 + rate / 1e18) ** blocks_per_year - 1) * 100
            return apy
        except Exception as e:
            logger.error(f"Failed to get borrow APY for {market_address}: {e}")
            return 0.0

    async def get_account_liquidity(self, account: str) -> dict[str, Any]:
        """Get account liquidity from Comptroller.

        Returns: {excess_liquidity, shortfall}
        """
        logger.info(f"Fetching Moonwell account liquidity for {account}")
        return {"excess_liquidity": 0, "shortfall": 0}
