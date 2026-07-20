# Limitations

Haircut is an open-source analytics tool, not a risk opinion, audit, rating, or
investment recommendation.

## Centrifuge

Live Centrifuge mode queries `https://api.centrifuge.io` for token issuance,
token price, outstanding redeem shares, and `tokenInstancePositions`. This makes
live HHI available for Centrifuge pools exposed through that indexer.

The liquidity term uses a queue-pressure proxy: issued shares less outstanding
pending and queued redeem shares. It is not a guarantee of same-block cash
redemption.

## Maple

Live Maple mode reads syrupUSDC pool state from Ethereum RPC and reads
`WithdrawalManagerQueue.totalShares()` from the verified Syrup USDC withdrawal
manager. Available liquidity is modeled as pool asset balance net of queued
shares converted to assets.

Maple HHI is not live in this release. A verified holder-balance indexer or
GraphQL field is required before it can be claimed as live.

## Ondo

Live Ondo mode is partial. It reads USDY total supply and the USDY oracle price
from Ethereum RPC. Public redemption-liquidity state was not exposed through the
verified callable surface used here, so the haircut liquidity term uses a
documented USDY-specific proxy ratio.

Ondo HHI is structurally out of scope for this tool because USDY is allowlist
gated and public holder distribution is not an institutional redemption-capacity
signal in the same way as an open tranche-token indexer.

## VaR History

Live VaR is now backed by a local SQLite history store. A single run cannot
create historical NAV observations. Haircut records live NAV on each invocation
and only computes VaR after 20 daily observations; before that, the UI reports
`insufficient history (n/20)`.

Backfill support must use real dated NAV/oracle/indexer history. Synthetic
backfills are not accepted as live VaR evidence.

## Haircut Calibration

The default haircut parameters are illustrative:

```text
H_base = 0.02
alpha = 0.30
beta = 0.015
```

They are not calibrated against real RWA default, recovery, loss, or redemption
delay data.
