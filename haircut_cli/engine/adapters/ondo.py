"""Ondo USDY partial live adapter."""

from __future__ import annotations

from dataclasses import dataclass

from web3 import Web3

from haircut_cli.engine.history_store import HistoryResult, HistoryStore
from haircut_cli.engine.risk_math import PoolSnapshot

USDY_TOKEN = "0x96f6ef951840721adbf46ac996b59e0235cb985c"
USDY_ORACLE = "0xa0219aa5b31e65bc920b5b6dfb8edf0988121de0"

ERC20_SUPPLY_ABI = [
    {
        "name": "totalSupply",
        "outputs": [{"type": "uint256"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    }
]

ORACLE_ABI = [
    {
        "name": "getPrice",
        "outputs": [{"type": "uint256"}],
        "inputs": [],
        "stateMutability": "view",
        "type": "function",
    }
]


@dataclass(frozen=True)
class OndoConfig:
    token_address: str = USDY_TOKEN
    oracle_address: str = USDY_ORACLE
    label: str = "Ondo USDY"
    asset: str = "USDY"
    token_decimals: int = 18
    oracle_decimals: int = 18
    liquidity_proxy_ratio: float = 0.08
    duration_years: float = 0.5


class OndoAdapter:
    """Fetch USDY token supply and oracle price with a documented caveat."""

    def __init__(
        self,
        rpc_url: str,
        web3: Web3 | None = None,
        history: HistoryStore | None = None,
    ) -> None:
        self.rpc_url = rpc_url
        self.web3 = web3 or Web3(Web3.HTTPProvider(rpc_url))
        self.history = history

    def fetch_snapshot(self, config: OndoConfig | None = None) -> PoolSnapshot:
        cfg = config or OndoConfig()
        if not self.web3.is_connected():
            raise ConnectionError(f"RPC endpoint is not reachable: {self.rpc_url}")

        token = self.web3.eth.contract(
            address=Web3.to_checksum_address(cfg.token_address),
            abi=ERC20_SUPPLY_ABI,
        )
        oracle = self.web3.eth.contract(
            address=Web3.to_checksum_address(cfg.oracle_address),
            abi=ORACLE_ABI,
        )
        supply = token.functions.totalSupply().call() / (10**cfg.token_decimals)
        price = oracle.functions.getPrice().call() / (10**cfg.oracle_decimals)
        nav = supply * price
        available_liquidity = supply * cfg.liquidity_proxy_ratio
        history = self._history_returns(cfg.token_address, nav)

        return PoolSnapshot(
            label=cfg.label,
            asset=cfg.asset,
            nav=nav,
            total_supply=supply,
            available_liquidity=available_liquidity,
            total_liquidity=supply,
            duration_years=cfg.duration_years,
            daily_nav_returns=history.returns,
            var_observation_count=history.observations,
            var_min_observations=history.minimum,
            source_notes=(
                "LIVE - Ondo partial. Supply and oracle price are live RPC "
                "reads. Public redemption liquidity is not exposed here, so "
                "the haircut liquidity term uses the configured USDY proxy "
                f"ratio ({cfg.liquidity_proxy_ratio:.2%}). HHI is structurally "
                "out of scope for allowlist-gated USDY."
            ),
        )

    def _history_returns(self, token_id: str, nav: float) -> HistoryResult:
        if self.history is None:
            return HistoryResult(returns=(), observations=0)
        self.history.record_nav("ondo", token_id, nav)
        return self.history.returns_for_var("ondo", token_id)
