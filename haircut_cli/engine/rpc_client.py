"""Generic ERC-4626 Multicall3 reader."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from eth_abi import encode
from web3 import Web3

from haircut_cli.engine.risk_math import PoolSnapshot

MULTICALL3_ADDRESS = "0xcA11bde05977b3631167028862bE2a173976CA11"
MULTICALL3_ABI = [
    {
        "inputs": [
            {
                "components": [
                    {"internalType": "address", "name": "target", "type": "address"},
                    {"internalType": "bytes", "name": "callData", "type": "bytes"},
                ],
                "internalType": "struct Multicall3.Call[]",
                "name": "calls",
                "type": "tuple[]",
            }
        ],
        "name": "aggregate",
        "outputs": [
            {"internalType": "uint256", "name": "blockNumber", "type": "uint256"},
            {"internalType": "bytes[]", "name": "returnData", "type": "bytes[]"},
        ],
        "stateMutability": "payable",
        "type": "function",
    }
]


@dataclass(frozen=True)
class VaultConfig:
    label: str
    address: str
    asset: str
    decimals: int = 18
    redeem_owner: str | None = None
    duration_years: float = 0.0
    synthetic_daily_nav_returns: tuple[float, ...] = ()
    synthetic_liquidity_ratio_history: tuple[float, ...] = ()


def load_vault_config(path: Path) -> list[VaultConfig]:
    """Load live-mode vault config from JSON."""

    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    vaults = payload.get("vaults")
    if not isinstance(vaults, list) or not vaults:
        raise ValueError("config must contain a non-empty 'vaults' list")

    return [
        VaultConfig(
            label=str(row["label"]),
            address=str(row["address"]),
            asset=str(row.get("asset", "ERC-4626 share")),
            decimals=int(row.get("decimals", 18)),
            redeem_owner=row.get("redeem_owner"),
            duration_years=float(row.get("duration_years", 0.0)),
            synthetic_daily_nav_returns=tuple(
                float(x) for x in row.get("synthetic_daily_nav_returns", [])
            ),
            synthetic_liquidity_ratio_history=tuple(
                float(x) for x in row.get("synthetic_liquidity_ratio_history", [])
            ),
        )
        for row in vaults
    ]


def rpc_source_label(rpc_url: str) -> str:
    """Return a short visible label for an RPC endpoint."""

    host = urlparse(rpc_url).netloc or rpc_url
    return f"LIVE - {host}"


class ERC4626MulticallReader:
    """Read generic ERC-4626 vault state through Multicall3."""

    def __init__(self, rpc_url: str, web3: Web3 | None = None) -> None:
        self.rpc_url = rpc_url
        self.web3 = web3 or Web3(Web3.HTTPProvider(rpc_url))

    def fetch_snapshots(self, vaults: list[VaultConfig]) -> list[PoolSnapshot]:
        """Fetch totalSupply, totalAssets, and maxRedeem for configured vaults."""

        if not self.web3.is_connected():
            raise ConnectionError(f"RPC endpoint is not reachable: {self.rpc_url}")

        calls: list[tuple[str, bytes]] = []
        call_vaults: list[VaultConfig] = []
        for vault in vaults:
            address = Web3.to_checksum_address(vault.address)
            owner = Web3.to_checksum_address(vault.redeem_owner or vault.address)
            calls.extend(
                [
                    (address, selector(self.web3, "totalSupply()")),
                    (address, selector(self.web3, "totalAssets()")),
                    (
                        address,
                        selector(self.web3, "maxRedeem(address)")
                        + encode(["address"], [owner]),
                    ),
                ]
            )
            call_vaults.append(vault)

        multicall = self.web3.eth.contract(
            address=Web3.to_checksum_address(MULTICALL3_ADDRESS),
            abi=MULTICALL3_ABI,
        )
        _block_number, return_data = multicall.functions.aggregate(calls).call()
        if len(return_data) != len(calls):
            raise RuntimeError("Multicall returned an unexpected number of results")

        snapshots: list[PoolSnapshot] = []
        for index, vault in enumerate(call_vaults):
            offset = index * 3
            total_supply = scale_uint(return_data[offset], vault.decimals)
            total_assets = scale_uint(return_data[offset + 1], vault.decimals)
            max_redeem = scale_uint(return_data[offset + 2], vault.decimals)
            snapshots.append(
                PoolSnapshot(
                    label=vault.label,
                    asset=vault.asset,
                    nav=total_assets,
                    total_supply=total_supply,
                    available_liquidity=max_redeem,
                    total_liquidity=total_supply,
                    duration_years=vault.duration_years,
                    daily_nav_returns=vault.synthetic_daily_nav_returns,
                    liquidity_ratio_history=vault.synthetic_liquidity_ratio_history,
                    source_notes=(
                        "Live ERC-4626 totals from RPC. VaR history, if present, "
                        "comes from config; HHI is unavailable without holder data."
                    ),
                )
            )
        return snapshots


def selector(web3: Web3, signature: str) -> bytes:
    """Return the four-byte EVM selector for a function signature."""

    return web3.keccak(text=signature)[:4]


def scale_uint(value: bytes, decimals: int) -> float:
    """Decode uint256 return data and scale by token decimals."""

    if len(value) < 32:
        raise ValueError("uint256 return data must be at least 32 bytes")
    return int.from_bytes(value[-32:], byteorder="big") / (10**decimals)
