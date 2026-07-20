"""Demo fixture loader."""

from __future__ import annotations

import json
from pathlib import Path

from haircut_cli.engine.risk_math import PoolSnapshot

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "fixtures" / "demo_pools.json"


def load_demo_pools(path: Path | None = None) -> list[PoolSnapshot]:
    """Load synthetic but realistic demo pool snapshots."""

    fixture_path = path or FIXTURE_PATH
    with fixture_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    pools: list[PoolSnapshot] = []
    for row in payload["pools"]:
        pools.append(
            PoolSnapshot(
                label=row["label"],
                asset=row["asset"],
                nav=float(row["nav"]),
                total_supply=float(row["total_supply"]),
                available_liquidity=float(row["available_liquidity"]),
                total_liquidity=float(row["total_liquidity"]),
                duration_years=float(row["duration_years"]),
                daily_nav_returns=tuple(float(x) for x in row["daily_nav_returns"]),
                holder_balances=tuple(float(x) for x in row["holder_balances"]),
                mint_24h=float(row.get("mint_24h", 0.0)),
                burn_24h=float(row.get("burn_24h", 0.0)),
                liquidity_ratio_history=tuple(
                    float(x) for x in row.get("liquidity_ratio_history", [])
                ),
                source_notes="Synthetic demo fixture; not live market data.",
            )
        )
    return pools
