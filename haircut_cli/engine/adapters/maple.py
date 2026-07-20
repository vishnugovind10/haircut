"""Maple Syrup ERC-4626 + WithdrawalManagerQueue adapter."""

from __future__ import annotations

from dataclasses import dataclass

from web3 import Web3

from haircut_cli.engine.history_store import HistoryResult, HistoryStore
from haircut_cli.engine.risk_math import PoolSnapshot

SYRUP_USDC_POOL = "0x80ac24aA929eaF5013f6436cdA2a7ba190f5Cc0b"
SYRUP_USDC_WITHDRAWAL_MANAGER = "0x1bc47a0Dd0FdaB96E9eF982fdf1F34DC6207cfE3"

POOL_ABI = [
    {
        "name": "totalAssets",
        "outputs": [{"type": "uint256"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "name": "totalSupply",
        "outputs": [{"type": "uint256"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "name": "asset",
        "outputs": [{"type": "address"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "name": "convertToAssets",
        "outputs": [{"type": "uint256"}],
        "inputs": [{"type": "uint256", "name": "shares"}],
        "stateMutability": "view",
        "type": "function",
    },
]

ERC20_ABI = [
    {
        "name": "balanceOf",
        "outputs": [{"type": "uint256"}],
        "inputs": [{"type": "address", "name": "account"}],
        "stateMutability": "view",
        "type": "function",
    }
]

WITHDRAWAL_MANAGER_ABI = [
    {
        "name": "totalShares",
        "outputs": [{"type": "uint256"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    }
]


@dataclass(frozen=True)
class MapleConfig:
    pool_address: str = SYRUP_USDC_POOL
    withdrawal_manager: str = SYRUP_USDC_WITHDRAWAL_MANAGER
    label: str = "Maple syrupUSDC"
    asset: str = "USDC"
    asset_decimals: int = 6
    share_decimals: int = 6
    duration_years: float = 0.25


class MapleAdapter:
    """Fetch Maple syrupUSDC pool and withdrawal queue liquidity."""

    def __init__(
        self,
        rpc_url: str,
        web3: Web3 | None = None,
        history: HistoryStore | None = None,
    ) -> None:
        self.rpc_url = rpc_url
        self.web3 = web3 or Web3(Web3.HTTPProvider(rpc_url))
        self.history = history

    def fetch_snapshot(self, config: MapleConfig | None = None) -> PoolSnapshot:
        cfg = config or MapleConfig()
        if not self.web3.is_connected():
            raise ConnectionError(f"RPC endpoint is not reachable: {self.rpc_url}")

        pool_address = Web3.to_checksum_address(cfg.pool_address)
        manager_address = Web3.to_checksum_address(cfg.withdrawal_manager)
        pool = self.web3.eth.contract(address=pool_address, abi=POOL_ABI)
        manager = self.web3.eth.contract(
            address=manager_address, abi=WITHDRAWAL_MANAGER_ABI
        )

        total_assets = pool.functions.totalAssets().call() / (10**cfg.asset_decimals)
        total_supply = pool.functions.totalSupply().call() / (10**cfg.share_decimals)
        asset_address = pool.functions.asset().call()
        asset = self.web3.eth.contract(address=asset_address, abi=ERC20_ABI)
        liquid_assets = asset.functions.balanceOf(pool_address).call() / (
            10**cfg.asset_decimals
        )
        queued_shares_raw = manager.functions.totalShares().call()
        queued_assets = pool.functions.convertToAssets(queued_shares_raw).call() / (
            10**cfg.asset_decimals
        )
        available_liquidity = max(liquid_assets - queued_assets, 0.0)
        history = self._history_returns(cfg.pool_address, total_assets)

        return PoolSnapshot(
            label=cfg.label,
            asset=cfg.asset,
            nav=total_assets,
            total_supply=total_supply,
            available_liquidity=available_liquidity,
            total_liquidity=total_assets,
            duration_years=cfg.duration_years,
            daily_nav_returns=history.returns,
            var_observation_count=history.observations,
            var_min_observations=history.minimum,
            source_notes=(
                "LIVE - Maple RPC. Liquidity is pool asset balance net of "
                "WithdrawalManagerQueue totalShares converted to assets. HHI "
                "is unavailable without a verified holder indexer."
            ),
        )

    def _history_returns(self, pool_id: str, nav: float) -> HistoryResult:
        if self.history is None:
            return HistoryResult(returns=(), observations=0)
        self.history.record_nav("maple", pool_id, nav)
        return self.history.returns_for_var("maple", pool_id)
