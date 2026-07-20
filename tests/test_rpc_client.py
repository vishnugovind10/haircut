from pathlib import Path

import pytest
from web3 import Web3

from haircut_cli.engine.rpc_client import (
    ERC4626MulticallReader,
    VaultConfig,
    load_vault_config,
    rpc_source_label,
    scale_uint,
    selector,
)


def uint(value: int) -> bytes:
    return value.to_bytes(32, "big")


class FakeAggregate:
    def __init__(self, calls, returns):
        self.calls = calls
        self.returns = returns

    def call(self):
        return 123, self.returns


class FakeFunctions:
    def __init__(self, returns):
        self.returns = returns
        self.seen_calls = None

    def aggregate(self, calls):
        self.seen_calls = calls
        return FakeAggregate(calls, self.returns)


class FakeContract:
    def __init__(self, returns):
        self.functions = FakeFunctions(returns)


class FakeEth:
    def __init__(self, returns):
        self.contract_instance = FakeContract(returns)

    def contract(self, address, abi):
        assert address == Web3.to_checksum_address(
            "0xcA11bde05977b3631167028862bE2a173976CA11"
        )
        assert abi
        return self.contract_instance


class FakeWeb3:
    def __init__(self, returns, connected=True):
        self.eth = FakeEth(returns)
        self.connected = connected

    def is_connected(self):
        return self.connected

    def keccak(self, text):
        return Web3.keccak(text=text)


def test_scale_uint_decodes_and_scales():
    assert scale_uint(uint(123000000), 6) == 123.0
    with pytest.raises(ValueError):
        scale_uint(b"\x01", 18)


def test_selector_uses_first_four_bytes():
    assert selector(Web3(), "totalSupply()") == Web3.keccak(text="totalSupply()")[:4]


def test_load_vault_config(tmp_path: Path):
    config_path = tmp_path / "pools.json"
    config_path.write_text(
        """
        {
          "vaults": [{
            "label": "Vault",
            "address": "0x0000000000000000000000000000000000000001",
            "asset": "USDC",
            "decimals": 6,
            "redeem_owner": "0x0000000000000000000000000000000000000002",
            "duration_years": 0.5,
            "synthetic_daily_nav_returns": [0.0],
            "synthetic_liquidity_ratio_history": [0.25]
          }]
        }
        """,
        encoding="utf-8",
    )
    vaults = load_vault_config(config_path)
    assert vaults[0].label == "Vault"
    assert vaults[0].decimals == 6
    assert vaults[0].synthetic_liquidity_ratio_history == (0.25,)


def test_load_vault_config_rejects_empty(tmp_path: Path):
    config_path = tmp_path / "pools.json"
    config_path.write_text('{"vaults": []}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_vault_config(config_path)


def test_rpc_source_label_uses_host():
    assert (
        rpc_source_label("https://ethereum.publicnode.com")
        == "LIVE - ethereum.publicnode.com"
    )


def test_fetch_snapshots_via_mocked_multicall():
    returns = [uint(1_000_000_000), uint(950_000_000), uint(200_000_000)]
    reader = ERC4626MulticallReader("http://rpc.local", web3=FakeWeb3(returns))
    snapshots = reader.fetch_snapshots(
        [
            VaultConfig(
                label="Vault",
                address="0x0000000000000000000000000000000000000001",
                asset="USDC",
                decimals=6,
                duration_years=0.5,
                synthetic_daily_nav_returns=(0.001,),
            )
        ]
    )
    assert snapshots[0].nav == 950.0
    assert snapshots[0].total_supply == 1000.0
    assert snapshots[0].available_liquidity == 200.0
    assert snapshots[0].source_notes.startswith("Live ERC-4626 totals")


def test_fetch_snapshots_rejects_disconnected_rpc():
    reader = ERC4626MulticallReader(
        "http://rpc.local", web3=FakeWeb3([], connected=False)
    )
    with pytest.raises(ConnectionError):
        reader.fetch_snapshots([])
