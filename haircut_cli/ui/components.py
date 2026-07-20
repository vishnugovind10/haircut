"""Reusable Rich renderables for the terminal UI."""

from __future__ import annotations

from rich.table import Table
from rich.text import Text

from haircut_cli.engine.risk_math import PoolMetrics, PoolSnapshot


def pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:,.2f}%"


def var_text(value: float | None, status: str) -> str:
    if value is not None:
        return pct(value)
    if status.startswith("insufficient history"):
        return status.replace("insufficient history ", "insuff ")
    return "n/a"


def amount(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:,.2f}"


def overview_table(metrics: list[PoolMetrics]) -> Table:
    table = Table(title="RWA Pool Risk Metrics", expand=True)
    table.add_column("Pool", style="bold")
    table.add_column("Asset")
    table.add_column("NAV", justify="right")
    table.add_column("24h Mint", justify="right")
    table.add_column("24h Burn", justify="right")
    table.add_column("Liquidity", justify="right")
    table.add_column("Haircut", justify="right")
    table.add_column("1d VaR", justify="right")
    table.add_column("HHI", justify="right")

    for row in metrics:
        table.add_row(
            row.label,
            row.asset,
            amount(row.nav),
            amount(row.mint_24h),
            amount(row.burn_24h),
            pct(row.liquidity_ratio),
            pct(row.dynamic_haircut),
            var_text(row.var_1d, row.var_status),
            f"{row.hhi_liquidity:.3f}" if row.hhi_liquidity is not None else "n/a",
        )
    return table


def sparkline(values: tuple[float, ...] | list[float]) -> Text:
    bars = "▁▂▃▄▅▆▇█"
    if not values:
        return Text("no history")
    low = min(values)
    high = max(values)
    if high == low:
        return Text(bars[0] * len(values))
    rendered = "".join(
        bars[min(int((value - low) / (high - low) * (len(bars) - 1)), len(bars) - 1)]
        for value in values
    )
    return Text(rendered)


def detail_table(snapshot: PoolSnapshot, metric: PoolMetrics) -> Table:
    table = Table(title=f"{snapshot.label} Detail", expand=True)
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Asset", snapshot.asset)
    table.add_row("NAV / totalAssets", amount(snapshot.nav))
    table.add_row("Total supply", amount(snapshot.total_supply))
    table.add_row(
        "Available redemption liquidity", amount(snapshot.available_liquidity)
    )
    table.add_row("Total liquidity denominator", amount(snapshot.total_liquidity))
    table.add_row("Weighted duration", f"{snapshot.duration_years:.2f} years")
    table.add_row("Liquidity ratio", pct(metric.liquidity_ratio))
    table.add_row("Dynamic haircut", pct(metric.dynamic_haircut))
    table.add_row("1d parametric VaR", var_text(metric.var_1d, metric.var_status))
    table.add_row(
        "HHI liquidity concentration",
        f"{metric.hhi_liquidity:.3f}" if metric.hhi_liquidity is not None else "n/a",
    )
    table.add_row(
        "Liquidity stress history", sparkline(snapshot.liquidity_ratio_history)
    )
    table.add_row("Source notes", snapshot.source_notes)
    return table
