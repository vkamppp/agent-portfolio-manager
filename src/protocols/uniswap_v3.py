"""Uniswap V3 integration for Base.

Uniswap V3 on Base provides concentrated liquidity AMM with multiple fee tiers.

SwapRouter02: 0x2626664c2603336E57B271c5C0b26F421741e481
QuoterV2:     0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.protocols.base_client import BaseClient
from src.utils.logger import get_logger

logger = get_logger("uniswap_v3")

ROUTER_ADDRESS = "0x2626664c2603336E57B271c5C0b26F421741e481"
QUOTER_ADDRESS = "0x3d4e44Eb1374240CE5F1B871ab261CD16335B76a"

# Common fee tiers (in hundredths of a bip)
FEE_LOWEST = 100    # 0.01%
FEE_LOW = 500       # 0.05%
FEE_MEDIUM = 3000   # 0.30%
FEE_HIGH = 10000    # 1.00%


@dataclass
class ExactInputSingleParams:
    token_in: str
    token_out: str
    fee: int
    recipient: str
    amount_in: int
    amount_out_minimum: int
    sqrt_price_limit_x96: int = 0


class UniswapV3Protocol:
    """Interface to Uniswap V3 on Base."""

    def __init__(self, client: BaseClient):
        self.client = client
        self.router = ROUTER_ADDRESS
        self.quoter = QUOTER_ADDRESS

    def build_exact_input_single_calldata(
        self, params: ExactInputSingleParams
    ) -> dict[str, Any]:
        """Build calldata for exactInputSingle swap.

        Function: exactInputSingle(ExactInputSingleParams)
        Selector: 0x414bf389
        """
        return {
            "protocol": "uniswap_v3",
            "function": "exactInputSingle",
            "selector": "0x414bf389",
            "params": {
                "tokenIn": params.token_in,
                "tokenOut": params.token_out,
                "fee": params.fee,
                "recipient": params.recipient,
                "amountIn": str(params.amount_in),
                "amountOutMinimum": str(params.amount_out_minimum),
                "sqrtPriceLimitX96": str(params.sqrt_price_limit_x96),
            },
            "router": self.router,
        }

    def build_exact_input_calldata(
        self,
        path: bytes,
        recipient: str,
        amount_in: int,
        amount_out_min: int,
    ) -> dict[str, Any]:
        """Build calldata for exactInput (multi-hop swap).

        Function: exactInput(ExactInputParams)
        Selector: 0xc04b8d59
        """
        return {
            "protocol": "uniswap_v3",
            "function": "exactInput",
            "selector": "0xc04b8d59",
            "params": {
                "path": path.hex(),
                "recipient": recipient,
                "amountIn": str(amount_in),
                "amountOutMinimum": str(amount_out_min),
            },
            "router": self.router,
        }

    def encode_path(self, tokens: list[str], fees: list[int]) -> bytes:
        """Encode a Uniswap V3 swap path.

        Path format: token0 + fee0 + token1 + fee1 + token2 + ...
        Each token is 20 bytes, each fee is 3 bytes.
        """
        if len(fees) != len(tokens) - 1:
            raise ValueError("Must have exactly len(tokens)-1 fees")

        path = b""
        for i, token in enumerate(tokens):
            addr = bytes.fromhex(token.replace("0x", ""))
            path += addr
            if i < len(fees):
                path += fees[i].to_bytes(3, "big")

        return path

    def get_best_fee_tier(self, token_in: str, token_out: str) -> int:
        """Suggest the best fee tier for a token pair.

        Heuristic:
        - ETH/stablecoin pairs: 0.05% (500)
        - Stablecoin pairs: 0.01% (100)
        - Other pairs: 0.30% (3000)
        """
        stables = {
            "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",  # USDC
            "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",  # USDbC
            "0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",  # DAI
        }
        weth = "0x4200000000000000000000000000000000000006"

        in_lower = token_in.lower()
        out_lower = token_out.lower()

        # Both stablecoins
        if in_lower in {s.lower() for s in stables} and out_lower in {s.lower() for s in stables}:
            return FEE_LOWEST  # 0.01%

        # One is WETH/ETH + stablecoin
        if (in_lower == weth.lower() or out_lower == weth.lower()) and (
            in_lower in {s.lower() for s in stables} or out_lower in {s.lower() for s in stables}
        ):
            return FEE_LOW  # 0.05%

        return FEE_MEDIUM  # 0.30%
