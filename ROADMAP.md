# Roadmap

## Protocol Refinement

- Ondo per-pool liquidity proxy refinement: identify any issuer-published or
  contract-readable redemption liquidity signal that can replace the documented
  USDY proxy ratio.
- Maple HHI source: verify whether Maple's public API exposes LP-level balances
  for syrupUSDC. If only aggregate pool data is exposed, keep HHI unavailable.
- Expand Centrifuge coverage beyond the default deJAAA token once additional
  active pool/token pairs are verified through the public API.

## Data and Alerts

- Expand backfill sources for real dated NAV history. Do not synthesize
  backfill data.
- Add webhook alerting for liquidity-ratio or haircut threshold breaches.
- Explore a Rust `ratatui`/`ethers-rs` port once the Python risk engine and
  adapter boundaries are stable.

## Contributor-Friendly Tasks

- Add one new synthetic demo RWA pool fixture with hand-checked metric output.
- Add a `--json` scripting shortcut that prints metric rows to stdout.
- Add CSV column documentation for exported metrics.
