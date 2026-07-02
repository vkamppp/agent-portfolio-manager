"""Aerodrome DEX integration for Base.

Aerodrome is the leading AMM/DEX on Base, forked from Velodrome on Optimism.
It uses a ve(3,3) tokenomics model with AERO as the governance token.
Supports both volatile and stable pool types.

Router: 0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.protocols.base_client import BaseClient
from src.utils.logger import get_logger
from src.utils.math_utils import token_to_raw

logger = get_logger("aerodrome")

ROUTER_ADDRESS = "0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43"
VOTER_ADDRESS = "0x16613524e02ad97eDfeF371bC883F2F5d6C480A5"


@dataclass
class SwapRoute:
    """A single hop in a swap route."""
    from_token: str
    to_token: str
    stable: bool  # True for stable pools, False for volatile
    factory: str = "0x420DD381b31aEf6683db6B902084cB0FFECe40Da"  # Default V2 factory


class AerodromeProtocol:
    """Interface to Aerodrome DEX on Base."""

    def __init__(self, client: BaseClient):
        self.client = client
        self.router = ROUTER_ADDRESS

    def build_swap_calldata(
        self,
        amount_in: int,
        amount_out_min: int,
        routes: list[SwapRoute],
        to: str,
        deadline: int,
    ) -> str:
        """Build calldata for swapExactTokensForTokens.

        Function: swapExactTokensForTokens(
            uint256 amountIn,
            uint256 amountOutMin,
            Route[] routes,
            address to,
            uint256 deadline
        )

        Note: This builds the calldata for use with Base MCP's send_calls.
        The actual transaction execution requires user approval.
        """
        # For complex ABI encoding, we produce the selector and note
        # that production usage should use web3.py or eth_abi for encoding
        selector = "0x8af6549a"  # swapExactTokensForTokens

        logger.info(
            f"Building Aerodrome swap: {amount_in} -> min {amount_out_min}, "
            f"{len(routes)} routes, to={to}"
        )

        # Return structured data for the agent to encode via web3
        return {
            "protocol": "aerodrome",
            "function": "swapExactTokensForTokens",
            "selector": selector,
            "params": {
                "amountIn": str(amount_in),
                "amountOutMin": str(amount_out_min),
                "routes": [
                    {
                        "from": r.from_token,
                        "to": r.to_token,
                        "stable": r.stable,
                        "factory": r.factory,
                    }
                    for r in routes
                ],
                "to": to,
                "deadline": deadline,
            },
            "router": self.router,
        }

    def build_add_liquidity_calldata(
        self,
        token_a: str,
        token_b: str,
        stable: bool,
        amount_a: int,
        amount_b: int,
        amount_a_min: int,
        amount_b_min: int,
        to: str,
        deadline: int,
    ) -> dict[str, Any]:
        """Build calldata for addLiquidity on Aerodrome."""
        selector = "0xe8e33700"  # addLiquidity

        return {
            "protocol": "aerodrome",
            "function": "addLiquidity",
            "selector": selector,
            "params": {
                "tokenA": token_a,
                "tokenB": token_b,
                "stable": stable,
                "amountADesired": str(amount_a),
                "amountBDesired": str(amount_b),
                "amountAMin": str(amount_a_min),
                "amountBMin": str(amount_b_min),
                "to": to,
                "deadline": deadline,
            },
            "router": self.router,
        }

    async def get_amounts_out(
        self, amount_in: int, routes: list[SwapRoute]
    ) -> int:
        """Get expected output amount for a swap (read-only quote).

        Calls getAmountsOut on the Aerodrome router.
        """
        # getAmountsOut(uint256,Route[]) selector: 0x5509a1ac
        # For simplicity, we use a direct RPC approach
        # Production: use web3.py contract.functions.getAmountsOut().call()
        logger.info(f"Getting Aerodrome quote for {amount_in} through {len(routes)} routes")

        # Return 0 as placeholder — real implementation needs full ABI encoding
        # The agent should use Base MCP or web3.py for actual quotes
        return 0
