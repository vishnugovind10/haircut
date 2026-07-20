import json
from pathlib import Path

from haircut_cli.engine.adapters.centrifuge import (
    POSITIONS_QUERY,
    TOKEN_QUERY,
    CentrifugeAdapter,
    CentrifugeConfig,
)
from haircut_cli.engine.risk_math import compute_pool_metrics


class FixtureClient:
    def __init__(self, payload):
        self.payload = payload

    def execute(self, query, variables=None):
        if query == TOKEN_QUERY:
            return {
                "token": self.payload["token"],
                "epochOutstandingRedeems": self.payload["epochOutstandingRedeems"],
            }
        if query == POSITIONS_QUERY:
            return {"tokenInstancePositions": self.payload["tokenInstancePositions"]}
        raise AssertionError(query)


def test_centrifuge_adapter_uses_recorded_graphql_fixture():
    fixture_path = Path("tests/fixtures/centrifuge_dejaaa_response.json")
    payload = json.loads(fixture_path.read_text(encoding="utf-8"))
    adapter = CentrifugeAdapter(client=FixtureClient(payload))

    snapshot = adapter.fetch_snapshot(CentrifugeConfig())
    metrics = compute_pool_metrics(snapshot)

    assert snapshot.label == "JAAA deRWA"
    assert snapshot.asset == "deJAAA"
    assert snapshot.nav == 7965401.336199501
    assert metrics.hhi_liquidity is not None
    assert metrics.var_status == "insufficient history (0/20)"
