from datetime import UTC, datetime, timedelta

from haircut_cli.engine.history_store import HistoryStore


def test_history_store_requires_minimum_daily_observations(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for day in range(3):
        store.record_nav("x", "pool", 100 + day, base + timedelta(days=day))

    result = store.returns_for_var("x", "pool", minimum=4)
    assert result.observations == 3
    assert result.returns == ()


def test_history_store_returns_daily_nav_changes(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    values = {"2026-01-01": 100, "2026-01-02": 102, "2026-01-03": 101}
    assert store.backfill_daily_nav("x", "pool", values) == 3
    result = store.returns_for_var("x", "pool", minimum=3)
    assert result.observations == 3
    assert result.returns == (0.02, -1 / 102)
