"""Centrifuge V3 GraphQL adapter."""

from __future__ import annotations

from dataclasses import dataclass

from haircut_cli.engine.adapters.graphql import GraphQLClient, to_float
from haircut_cli.engine.history_store import HistoryResult, HistoryStore
from haircut_cli.engine.risk_math import PoolSnapshot

CENTRIFUGE_ENDPOINT = "https://api.centrifuge.io"
DEFAULT_TOKEN_ID = "0x00010000000000030000000000000001"

TOKEN_QUERY = """
query($id: String!) {
  token(id: $id) {
    id
    poolId
    name
    symbol
    decimals
    totalIssuance
    tokenPrice
    tokenPriceComputedAt
    pool { name currency decimals isActive }
  }
  epochOutstandingRedeems(where: { tokenId: $id }, limit: 100) {
    totalCount
    items { pendingSharesAmount queuedSharesAmount }
  }
}
"""

POSITIONS_QUERY = """
query($tokenId: String!, $offset: Int!, $limit: Int!) {
  tokenInstancePositions(
    where: { tokenId: $tokenId, balance_gt: "0" }
    limit: $limit
    offset: $offset
  ) {
    totalCount
    items { accountAddress balance tokenId updatedAt }
  }
}
"""


@dataclass(frozen=True)
class CentrifugeConfig:
    token_id: str = DEFAULT_TOKEN_ID
    duration_years: float = 0.5


class CentrifugeAdapter:
    """Fetch Centrifuge pool state and live HHI from the public API."""

    def __init__(
        self,
        endpoint: str = CENTRIFUGE_ENDPOINT,
        client: GraphQLClient | None = None,
        history: HistoryStore | None = None,
    ) -> None:
        self.client = client or GraphQLClient(endpoint)
        self.history = history

    def fetch_snapshot(self, config: CentrifugeConfig | None = None) -> PoolSnapshot:
        """Fetch one Centrifuge token snapshot from verified GraphQL fields."""

        cfg = config or CentrifugeConfig()
        data = self.client.execute(TOKEN_QUERY, {"id": cfg.token_id})
        token = data.get("token")
        if not token:
            raise ValueError(f"Centrifuge token not found: {cfg.token_id}")

        decimals = int(token["decimals"])
        total_supply = to_float(token["totalIssuance"], decimals)
        price = to_float(token["tokenPrice"], decimals)
        nav = total_supply * price
        pending_shares = sum(
            to_float(item.get("pendingSharesAmount"), decimals)
            + to_float(item.get("queuedSharesAmount"), decimals)
            for item in data["epochOutstandingRedeems"]["items"]
        )
        available_liquidity = max(total_supply - pending_shares, 0.0)
        holder_balances = self._fetch_holder_balances(cfg.token_id, decimals)
        history = self._history_returns(cfg.token_id, nav)

        return PoolSnapshot(
            label=token["pool"]["name"] or token["name"],
            asset=token["symbol"],
            nav=nav,
            total_supply=total_supply,
            available_liquidity=available_liquidity,
            total_liquidity=total_supply,
            duration_years=cfg.duration_years,
            daily_nav_returns=history.returns,
            holder_balances=tuple(holder_balances),
            var_observation_count=history.observations,
            var_min_observations=history.minimum,
            source_notes=(
                "LIVE - Centrifuge API. HHI uses tokenInstancePositions; "
                "liquidity subtracts outstanding redeem shares from issuance."
            ),
        )

    def _fetch_holder_balances(self, token_id: str, decimals: int) -> list[float]:
        balances: list[float] = []
        offset = 0
        limit = 100
        while True:
            data = self.client.execute(
                POSITIONS_QUERY,
                {"tokenId": token_id, "offset": offset, "limit": limit},
            )
            page = data["tokenInstancePositions"]
            balances.extend(
                to_float(item["balance"], decimals) for item in page["items"]
            )
            offset += limit
            if offset >= int(page["totalCount"]) or not page["items"]:
                return balances

    def _history_returns(self, token_id: str, nav: float) -> HistoryResult:
        if self.history is None:
            return HistoryResult(returns=(), observations=0)
        self.history.record_nav("centrifuge", token_id, nav)
        return self.history.returns_for_var("centrifuge", token_id)
