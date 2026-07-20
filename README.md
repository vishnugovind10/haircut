# Haircut

An open-source terminal for quantifying liquidity and redemption risk in
tokenized RWA pools: dynamic haircuts, on-chain VaR, and LP concentration,
computed from demo fixtures, generic ERC-4626 vault state, and verified
protocol-specific adapters.

![Haircut demo terminal](docs/tui-demo.svg)

## Status

| Area | Status |
| --- | --- |
| Demo mode | Working. Uses synthetic fixture pools in `fixtures/demo_pools.json`. |
| Risk math | Working. Pure functions tested against hand-computed fixtures. |
| Generic ERC-4626 live mode | Working for `totalSupply`, `totalAssets`, and `maxRedeem(address)` through Multicall3. |
| Centrifuge adapter | Live. Uses the public Centrifuge GraphQL API for token price, issuance, redeem queue pressure, and HHI from token positions. |
| Maple adapter | Live haircut. Reads syrupUSDC ERC-4626 state and WithdrawalManagerQueue state from Ethereum RPC. HHI unavailable. |
| Ondo adapter | Live partial haircut. Reads USDY supply and oracle price from Ethereum RPC; liquidity term uses a documented proxy ratio. HHI structurally unavailable. |
| Live VaR | Real only after the local SQLite store has 20 daily observations. Cold starts show `insufficient history (n/20)`. |

Local verification on 2026-07-20:

```text
python -m pytest --cov-fail-under=90
26 passed, 3 deselected, 1 warning
engine coverage: 94.23%

python -m ruff check .
All checks passed.

python -m black --check .
15 files would be left unchanged.

python -m pytest -m live tests/live -q
3 passed, 1 warning
```

## Quickstart

From a clone:

```bash
python -m pip install -e ".[dev]"
haircut --demo
```

From GitHub with `pipx`:

```bash
pipx install git+https://github.com/vishnugovind10/haircut.git
haircut --demo
```

Export the current metric table without opening the TUI:

```bash
haircut --demo --export both --output exports
```

Live generic ERC-4626 mode:

```bash
haircut --rpc https://ethereum.publicnode.com --config examples/pools.example.json
```

Protocol adapters:

```bash
haircut --protocol centrifuge
haircut --protocol maple --rpc https://ethereum.publicnode.com
haircut --protocol ondo --rpc https://ethereum.publicnode.com
```

The screen header always shows either `DATA SOURCE: DEMO DATA` or
`DATA SOURCE: LIVE - <protocol>`.

## Metrics

```text
Dynamic haircut
H_t = H_base + alpha * (1 - L_available / L_total) + beta * duration_weighted

L_available / L_total is immediate redemption liquidity ratio in [0, 1].
duration_weighted is weighted-average maturity in years.
Defaults: H_base = 0.02, alpha = 0.30, beta = 0.015.
These defaults are illustrative, not calibrated against observed RWA loss data.

On-chain VaR, parametric 1-day
VaR_gamma = mu_dNAV - z_gamma * sigma_dNAV * sqrt(dt)

The function accepts a daily NAV return series. Live protocol adapters record
NAV into a local SQLite store and compute VaR only after 20 daily observations.
Before that threshold, the UI reports insufficient history.

HHI liquidity concentration
HHI_L = sum((S_i / S_total)^2)

Real holder balances require an indexer, subgraph, or Transfer event scan.
Centrifuge live mode computes HHI from public `tokenInstancePositions`; Maple
and Ondo do not currently ship live HHI.
```

## Architecture

```text
              +----------------------+
              | haircut CLI / TUI    |
              +----------+-----------+
                         |
          +--------------+---------------+
          |                              |
+---------v----------+        +----------v----------+
| Demo fixture source |        | Live protocol source |
| fixtures/*.json     |        | RPC / GraphQL        |
+---------+----------+        +----------+----------+
          |                              |
          +--------------+---------------+
                         |
              +----------v-----------+
              | Pure risk engine     |
              | haircut / VaR / HHI  |
              +----------+-----------+
                         |
              +----------v-----------+
              | Textual UI + exports |
              | Rich table JSON CSV  |
              +----------------------+
```

## CLI

```text
haircut --demo
haircut --rpc <url> --config pools.json
haircut --protocol centrifuge
haircut --protocol maple --rpc <url>
haircut --protocol ondo --rpc <url>
haircut --demo --export json --output exports
haircut --demo --print-table
```

Keybindings in the TUI:

```text
[1] overview  [D] detail  [R] refresh  [S] export JSON/CSV  [Q] quit
```

## Repository Scope

Haircut is meant to be a credible baseline for RWA risk analytics, not a claim
that every RWA protocol is fully solved. Centrifuge HHI is live because a public
position indexer is available. Maple HHI and Ondo HHI remain unavailable for the
reasons stated in `LIMITATIONS.md`.

See `LIMITATIONS.md` before using output in institutional material.
