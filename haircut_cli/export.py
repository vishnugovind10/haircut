"""Metric export helpers."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from haircut_cli.engine.risk_math import PoolMetrics


def metrics_to_rows(metrics: list[PoolMetrics]) -> list[dict[str, object]]:
    return [asdict(metric) for metric in metrics]


def export_metrics(
    metrics: list[PoolMetrics],
    output_dir: Path | str = "exports",
) -> tuple[Path, Path]:
    """Export metrics as JSON and CSV."""

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    rows = metrics_to_rows(metrics)
    json_path = directory / "haircut_metrics.json"
    csv_path = directory / "haircut_metrics.csv"
    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    return json_path, csv_path
