# Roadmap

## Verified Protocol Adapters

- Ondo USDY/OUSG adapter: confirm deployed contract addresses against
  Etherscan, confirm whether `totalSupply` and oracle price behavior match
  generic ERC-4626 assumptions, then add fixture-vs-live parity tests.
- Centrifuge V3 pool adapter: confirm the V3 pool ABI, model epoch-based
  redemption queues, and avoid treating `maxRedeem` as immediate liquidity
  unless verified.
- Maple pool adapter: confirm SYRUP pool ABI, lockup and cooldown mechanics,
  and map those mechanics into the liquidity-ratio denominator.

## Data and Alerts

- Add SQLite storage for historical NAV snapshots so VaR can use real observed
  series instead of fixture or config-provided returns.
- Add webhook alerting for liquidity-ratio or haircut threshold breaches.
- Explore a Rust `ratatui`/`ethers-rs` port once the Python metric model and
  adapter boundaries are stable.

## Contributor-Friendly Tasks

- Add one new synthetic demo RWA pool fixture with hand-checked metric output.
- Add a `--json` scripting shortcut that prints metric rows to stdout.
- Add CSV column documentation for exported metrics.
