from pathlib import Path

from haircut_cli.engine.demo_source import load_demo_pools
from haircut_cli.engine.risk_math import compute_metric_table


def test_load_demo_fixture_has_pool_state():
    pools = load_demo_pools()
    assert len(pools) == 5
    assert all(pool.source_notes.startswith("Synthetic demo fixture") for pool in pools)
    assert pools[0].liquidity_ratio_history


def test_load_demo_fixture_from_custom_path(tmp_path: Path):
    fixture = tmp_path / "demo.json"
    fixture.write_text(
        """
        {
          "pools": [{
            "label": "Demo",
            "asset": "USDC",
            "nav": 100,
            "total_supply": 100,
            "available_liquidity": 20,
            "total_liquidity": 100,
            "duration_years": 1,
            "daily_nav_returns": [0.0],
            "holder_balances": [60, 40],
            "liquidity_ratio_history": [0.2]
          }]
        }
        """,
        encoding="utf-8",
    )
    pools = load_demo_pools(fixture)
    metrics = compute_metric_table(pools)
    assert pools[0].label == "Demo"
    assert metrics[0].hhi_liquidity == 0.52
