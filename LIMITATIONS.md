# Limitations

Haircut is an open-source analytics tool, not a risk opinion, audit, rating, or
investment recommendation.

## Live Coverage

Live mode covers generic ERC-4626 vaults only. It reads `totalSupply`,
`totalAssets`, and `maxRedeem(address)` through Multicall3. No Ondo,
Centrifuge, Maple, or other protocol-specific adapter is verified working in
this release.

## VaR History

The VaR function accepts a daily NAV return series. In demo mode that series is
synthetic fixture history. In live mode Haircut does not yet build historical
NAV series from chain state; any live config history is user-supplied.

## HHI Concentration

HHI concentration requires holder or LP balances. The Phase 1 RPC adapter does
not enumerate holders, scan transfer logs, or query an indexer. HHI is available
for demo fixtures and future indexed adapters, not generic live RPC mode.

## Haircut Calibration

The default haircut parameters are illustrative:

```text
H_base = 0.02
alpha = 0.30
beta = 0.015
```

They are not calibrated against real RWA default, recovery, loss, or redemption
delay data.
