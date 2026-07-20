# Centrifuge Adapter

Haircut's Centrifuge adapter uses the public GraphQL endpoint:

```text
https://api.centrifuge.io
```

The default validation target is the active deJAAA token:

```text
token id: 0x00010000000000030000000000000001
pool: JAAA deRWA
```

## Token Query

```graphql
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
```

## Position Query

```graphql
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
```

## Recorded Response Shape

The unit test fixture in `tests/fixtures/centrifuge_dejaaa_response.json` was
captured from the live endpoint during the Phase 2 build. The live smoke run
returned:

```text
pool: JAAA deRWA
asset: deJAAA
NAV: 7,965,401.336199501
HHI: 0.4569652771326974
VaR: insufficient history (1/20)
```

HHI is computed from all positive `tokenInstancePositions.balance` values. The
haircut liquidity ratio subtracts outstanding pending and queued redeem shares
from token issuance; it is a queue-pressure proxy, not a same-block cash
redemption guarantee.
