"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rich.console import Console

from haircut_cli.app import HaircutApp
from haircut_cli.engine.adapters.centrifuge import (
    CentrifugeAdapter,
    CentrifugeConfig,
)
from haircut_cli.engine.adapters.maple import MapleAdapter
from haircut_cli.engine.adapters.ondo import OndoAdapter
from haircut_cli.engine.demo_source import load_demo_pools
from haircut_cli.engine.history_store import HistoryStore
from haircut_cli.engine.risk_math import compute_metric_table
from haircut_cli.engine.rpc_client import (
    ERC4626MulticallReader,
    load_vault_config,
    rpc_source_label,
)
from haircut_cli.export import export_metrics, metrics_to_rows
from haircut_cli.ui.components import overview_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="haircut",
        description="Terminal risk metrics for tokenized RWA pools.",
    )
    parser.add_argument("--demo", action="store_true", help="Use bundled demo data.")
    parser.add_argument("--rpc", help="RPC URL for generic ERC-4626 live mode.")
    parser.add_argument("--config", type=Path, help="JSON config of live vaults.")
    parser.add_argument(
        "--protocol",
        choices=["erc4626", "centrifuge", "maple", "ondo"],
        default="erc4626",
        help="Live adapter to use.",
    )
    parser.add_argument(
        "--centrifuge-token-id",
        help="Centrifuge token id for --protocol centrifuge.",
    )
    parser.add_argument(
        "--history-db",
        type=Path,
        help="SQLite path for live NAV history. Defaults to ~/.haircut/history.db.",
    )
    parser.add_argument(
        "--export", choices=["json", "csv", "both"], help="Export and exit."
    )
    parser.add_argument(
        "--output", type=Path, default=Path("exports"), help="Export directory."
    )
    parser.add_argument(
        "--print-table", action="store_true", help="Print overview and exit."
    )
    return parser


def load_source(args: argparse.Namespace):
    history = (
        HistoryStore(args.history_db)
        if args.rpc or args.protocol != "erc4626"
        else None
    )

    if args.protocol == "centrifuge":
        adapter = CentrifugeAdapter(history=history)
        config = CentrifugeConfig(
            token_id=args.centrifuge_token_id or CentrifugeConfig().token_id
        )
        return lambda: [adapter.fetch_snapshot(config)], "LIVE - Centrifuge"

    if args.protocol == "maple":
        if not args.rpc:
            raise SystemExit("--rpc is required with --protocol maple")
        adapter = MapleAdapter(args.rpc, history=history)
        return lambda: [adapter.fetch_snapshot()], "LIVE - Maple"

    if args.protocol == "ondo":
        if not args.rpc:
            raise SystemExit("--rpc is required with --protocol ondo")
        adapter = OndoAdapter(args.rpc, history=history)
        return lambda: [adapter.fetch_snapshot()], "LIVE - Ondo (partial)"

    if args.rpc:
        if args.config is None:
            raise SystemExit("--config is required with --rpc")
        vaults = load_vault_config(args.config)
        reader = ERC4626MulticallReader(args.rpc)
        return lambda: reader.fetch_snapshots(vaults), rpc_source_label(args.rpc)

    return load_demo_pools, "DEMO DATA"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    loader, source_label = load_source(args)
    snapshots = loader()
    metrics = compute_metric_table(snapshots)

    if args.export:
        json_path, csv_path = export_metrics(metrics, args.output)
        if args.export == "json":
            csv_path.unlink(missing_ok=True)
            print(json_path)
        elif args.export == "csv":
            json_path.unlink(missing_ok=True)
            print(csv_path)
        else:
            print(json.dumps({"json": str(json_path), "csv": str(csv_path)}))
        return 0

    if args.print_table:
        console = Console()
        console.print(f"DATA SOURCE: {source_label}")
        console.print(overview_table(metrics))
        console.print_json(data=metrics_to_rows(metrics))
        return 0

    app = HaircutApp(loader, source_label)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
