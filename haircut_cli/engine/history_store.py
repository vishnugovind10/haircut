"""Local SQLite history for live NAV observations."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

MIN_VAR_OBSERVATIONS = 20


@dataclass(frozen=True)
class HistoryResult:
    returns: tuple[float, ...]
    observations: int
    minimum: int = MIN_VAR_OBSERVATIONS


def default_history_path() -> Path:
    """Return the default user-level history database path."""

    return Path.home() / ".haircut" / "history.db"


class HistoryStore:
    """Store live NAV observations and derive daily returns."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_history_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS nav_observations (
                    source TEXT NOT NULL,
                    pool_id TEXT NOT NULL,
                    observed_at TEXT NOT NULL,
                    nav REAL NOT NULL,
                    PRIMARY KEY (source, pool_id, observed_at)
                )
                """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_nav_observations_pool_time
                ON nav_observations (source, pool_id, observed_at)
                """)

    def record_nav(
        self,
        source: str,
        pool_id: str,
        nav: float,
        observed_at: datetime | None = None,
    ) -> None:
        """Record one live NAV observation."""

        timestamp = observed_at or datetime.now(UTC)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO nav_observations
                (source, pool_id, observed_at, nav)
                VALUES (?, ?, ?, ?)
                """,
                (source, pool_id, timestamp.isoformat(), nav),
            )

    def returns_for_var(
        self,
        source: str,
        pool_id: str,
        *,
        minimum: int = MIN_VAR_OBSERVATIONS,
    ) -> HistoryResult:
        """Return daily NAV returns once enough observations exist."""

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT observed_at, nav
                FROM nav_observations
                WHERE source = ? AND pool_id = ?
                ORDER BY observed_at ASC
                """,
                (source, pool_id),
            ).fetchall()

        daily_last: dict[str, float] = {}
        for observed_at, nav in rows:
            daily_last[observed_at[:10]] = float(nav)

        ordered = [daily_last[key] for key in sorted(daily_last)]
        returns = []
        for previous, current in zip(ordered, ordered[1:], strict=False):
            if previous > 0:
                returns.append((current - previous) / previous)

        if len(ordered) < minimum:
            return HistoryResult(returns=(), observations=len(ordered), minimum=minimum)
        return HistoryResult(
            returns=tuple(returns), observations=len(ordered), minimum=minimum
        )

    def backfill_daily_nav(
        self,
        source: str,
        pool_id: str,
        values: dict[str, float],
    ) -> int:
        """Backfill real dated NAV values from an external source."""

        grouped: dict[str, list[float]] = defaultdict(list)
        for date_key, nav in values.items():
            grouped[date_key].append(float(nav))

        inserted = 0
        with self._connect() as conn:
            for date_key, navs in grouped.items():
                timestamp = f"{date_key}T23:59:59+00:00"
                conn.execute(
                    """
                    INSERT OR REPLACE INTO nav_observations
                    (source, pool_id, observed_at, nav)
                    VALUES (?, ?, ?, ?)
                    """,
                    (source, pool_id, timestamp, navs[-1]),
                )
                inserted += 1
        return inserted
