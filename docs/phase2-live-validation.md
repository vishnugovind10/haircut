# Phase 2 Live Validation

Validation date: 2026-07-20.

## Sources Checked

- Centrifuge API docs: `https://docs.centrifuge.io/developer/centrifuge-api/`
- Centrifuge endpoint: `https://api.centrifuge.io`
- Maple Syrup addresses: `https://syrup.gitbook.io/syrup/technical-resources/addresses`
- Maple WithdrawalManagerQueue docs:
  `https://docs.maple.finance/technical-resources/withdrawal-managers/withdrawal-manager-queue`
- Ondo USDY source context: `https://github.com/ondoprotocol/usdy`
- USDY oracle address: `0xa0219aa5b31e65bc920b5b6dfb8edf0988121de0`

## Commands

```bash
python -m pytest -m live tests/live -q
```

Result:

```text
3 passed, 1 warning
```

## Adapter Smoke Runs

```bash
haircut --protocol centrifuge --print-table --history-db .haircut-test-history.db
```

Observed:

```text
pool: JAAA deRWA
asset: deJAAA
NAV: 7,965,401.336199501
HHI: 0.4569652771326974
VaR: insufficient history (1/20)
```

```bash
haircut --protocol maple --rpc https://ethereum.publicnode.com --print-table \
  --history-db .haircut-maple-test.db
```

Observed:

```text
pool: Maple syrupUSDC
asset: USDC
NAV: 1,381,920,608.809475
liquidity ratio: 0.00%
VaR: insufficient history (1/20)
```

```bash
haircut --protocol ondo --rpc https://ethereum.publicnode.com --print-table \
  --history-db .haircut-ondo-test.db
```

Observed:

```text
pool: Ondo USDY
asset: USDY
NAV: 1,107,984,988.716495
liquidity ratio: 8.00% documented proxy
VaR: insufficient history (1/20)
```

Ondo caveat: the USDY oracle accepted `getPrice()` during validation.
Chainlink-style `latestAnswer()` and `latestRoundData()` reverted on the
oracle address, so the adapter uses `getPrice()`.
