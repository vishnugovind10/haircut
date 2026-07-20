import pytest

from haircut_cli.engine.adapters.centrifuge import CentrifugeAdapter
from haircut_cli.engine.adapters.maple import MapleAdapter
from haircut_cli.engine.adapters.ondo import OndoAdapter
from haircut_cli.engine.risk_math import compute_pool_metrics

RPC = "https://ethereum.publicnode.com"


@pytest.mark.live
def test_centrifuge_live_dejaaa_snapshot():
    snapshot = CentrifugeAdapter().fetch_snapshot()
    metrics = compute_pool_metrics(snapshot)
    assert snapshot.nav > 0
    assert metrics.hhi_liquidity is not None


@pytest.mark.live
def test_maple_live_syrupusdc_snapshot():
    snapshot = MapleAdapter(RPC).fetch_snapshot()
    assert snapshot.nav > 0
    assert snapshot.source_notes.startswith("LIVE - Maple")


@pytest.mark.live
def test_ondo_live_usdy_partial_snapshot():
    snapshot = OndoAdapter(RPC).fetch_snapshot()
    assert snapshot.nav > 0
    assert "Ondo partial" in snapshot.source_notes
