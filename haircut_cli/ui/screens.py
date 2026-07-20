"""Textual screens."""

from __future__ import annotations

from textual.screen import Screen
from textual.widgets import Static

from haircut_cli.engine.risk_math import PoolMetrics, PoolSnapshot
from haircut_cli.ui.components import detail_table


class PoolDetailScreen(Screen[None]):
    """Detail screen for the selected pool."""

    BINDINGS = [("escape", "app.pop_screen", "Back")]

    def __init__(self, snapshot: PoolSnapshot, metric: PoolMetrics) -> None:
        super().__init__()
        self.snapshot = snapshot
        self.metric = metric

    def compose(self):
        yield Static(detail_table(self.snapshot, self.metric))
