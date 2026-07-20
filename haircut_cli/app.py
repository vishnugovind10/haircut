"""Textual application."""

from __future__ import annotations

from collections.abc import Callable

from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Static

from haircut_cli.engine.risk_math import PoolMetrics, PoolSnapshot, compute_metric_table
from haircut_cli.export import export_metrics
from haircut_cli.ui.components import overview_table
from haircut_cli.ui.screens import PoolDetailScreen


class HaircutApp(App[None]):
    """RWA risk metrics TUI."""

    CSS = """
    Screen {
        padding: 1;
    }
    #source {
        text-style: bold;
        color: $warning;
        margin-bottom: 1;
    }
    """
    BINDINGS = [
        ("1", "overview", "Overview"),
        ("d", "detail", "Detail"),
        ("r", "refresh", "Refresh"),
        ("s", "export", "Export"),
        ("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        snapshots_loader: Callable[[], list[PoolSnapshot]],
        source_label: str,
    ) -> None:
        super().__init__()
        self.snapshots_loader = snapshots_loader
        self.source_label = source_label
        self.snapshots: list[PoolSnapshot] = []
        self.metrics: list[PoolMetrics] = []
        self.source_widget = Static(id="source")
        self.table_widget = Static()

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield self.source_widget
        yield self.table_widget
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        self.snapshots = self.snapshots_loader()
        self.metrics = compute_metric_table(self.snapshots)
        self.source_widget.update(f"DATA SOURCE: {self.source_label}")
        self.table_widget.update(overview_table(self.metrics))

    def action_overview(self) -> None:
        self.table_widget.update(overview_table(self.metrics))

    def action_detail(self) -> None:
        if not self.snapshots or not self.metrics:
            return
        self.push_screen(PoolDetailScreen(self.snapshots[0], self.metrics[0]))

    def action_refresh(self) -> None:
        self.refresh_data()

    def action_export(self) -> None:
        json_path, csv_path = export_metrics(self.metrics)
        self.notify(f"Exported {json_path} and {csv_path}")
