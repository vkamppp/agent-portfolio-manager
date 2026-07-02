"""Base chain RPC client for on-chain reads and transaction building."""

from __future__ import annotations

import json
from typing import Any

import httpx

from src.utils.logger import get_logger

logger = get_logger("base_client")

# Well-known token addresses on Base mainnet
TOKEN_REGISTRY: dict[str, dict[str, Any]] = {
    "ETH": {
        "address": "0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE",
        "decimals": 18,
        "is_native": True,
    },
    "WETH": {
        "address": "0x4200000000000000000000000000000000000006",
        "decimals": 18,
        "is_native": False,
    },
    "USDC": {
        "address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "decimals": 6,
        "is_native": False,
    },
    "USDbC": {
        "address": "0xd9aAEc86B65D86f6A7B5B1b0c42FFA531710b6CA",
        "decimals": 6,
        "is_native": False,
    },
    "DAI": {
        "address": "0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",
        "decimals": 18,
        "is_native": False,
    },
    "cbETH": {
        "address": "0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22",
        "decimals": 18,
        "is_native": False,
    },
    "AERO": {
        "address": "0x940181a94A35A4569E4529A3CDfB74e38FD98631",
        "decimals": 18,
        "is_native": False,
    },
}


class BaseClient:
    """Client for interacting with Base chain via JSON-RPC."""

    def __init__(self, rpc_url: str = "https://mainnet.base.org", chain_id: int = 8453):
        self.rpc_url = rpc_url
        self.chain_id = chain_id
        self._request_id = 0

    async def _rpc(self, method: str, params: list[Any] | None = None) -> Any:
        """Make a JSON-RPC call."""
        self._request_id += 1
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or [],
            "id": self._request_id,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.rpc_url, json=payload)
            data = response.json()

        if "error" in data:
            raise Exception(f"RPC error [{method}]: {data['error']}")

        return data.get("result")

    async def get_eth_balance(self, address: str) -> int:
        """Get native ETH balance in wei."""
        result = await self._rpc("eth_getBalance", [address, "latest"])
        return int(result, 16) if result else 0

    async def get_token_balance(self, token_address: str, wallet_address: str) -> int:
        """Get ERC-20/B20 token balance in raw units."""
        # balanceOf(address) = 0x70a08231
        padded = wallet_address.lower().replace("0x", "").zfill(64)
        calldata = f"0x70a08231{padded}"

        result = await self._rpc(
            "eth_call", [{"to": token_address, "data": calldata}, "latest"]
        )
        return int(result, 16) if result else 0

    async def get_block_number(self) -> int:
        """Get latest block number."""
        result = await self._rpc("eth_blockNumber")
        return int(result, 16)

    async def get_gas_price(self) -> int:
        """Get current gas price in wei."""
        result = await self._rpc("eth_gasPrice")
        return int(result, 16)

    async def eth_call(self, to: str, data: str, block: str = "latest") -> str:
        """Execute a read-only eth_call."""
        result = await self._rpc("eth_call", [{"to": to, "data": data}, block])
        return result or "0x"

    def encode_function_call(self, selector: str, *args: str) -> str:
        """Encode a simple function call with pre-padded args."""
        return selector + "".join(args)

    @staticmethod
    def pad_address(address: str) -> str:
        """Pad an address to 32 bytes."""
        return address.lower().replace("0x", "").zfill(64)

    @staticmethod
    def pad_uint256(value: int) -> str:
        """Pad a uint256 value to 32 bytes."""
        return hex(value)[2:].zfill(64)

    def build_approve_calldata(self, spender: str, amount: int) -> str:
        """Build ERC-20 approve calldata."""
        return self.encode_function_call(
            "0x095ea7b3",
            self.pad_address(spender),
            self.pad_uint256(amount),
        )

    def build_transfer_calldata(self, to: str, amount: int) -> str:
        """Build ERC-20 transfer calldata."""
        return self.encode_function_call(
            "0xa9059cbb",
            self.pad_address(to),
            self.pad_uint256(amount),
        )

    def build_send_calls(self, calls: list[dict[str, str]], chain: str = "base") -> dict:
        """Build a send_calls payload for Base MCP execution.

        Each call: {"to": addr, "data": calldata, "value": hex_value}
        """
        return {
            "calls": calls,
            "chain": chain,
        }
