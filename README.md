# Haircut

An open-source terminal for quantifying liquidity and redemption risk in
tokenized RWA pools: dynamic haircuts, on-chain VaR, and LP concentration,
computed from demo fixtures or generic ERC-4626 vault state.

![Haircut demo terminal](docs/tui-demo.svg)

## Status

| Area | Status |
| --- | --- |
| Demo mode | Working. Uses synthetic fixture pools in `fixtures/demo_pools.json`. |
| Risk math | Working. Pure functions tested against hand-computed fixtures. |
| Live mode | Working for generic ERC-4626 `totalSupply`, `totalAssets`, and `maxRedeem(address)` through Multicall3. |
| VaR history | Demo/config-provided only. Live mode does not yet build historical NAV series. |
| HHI concentration | Demo fixture only. Generic RPC live mode has no holder indexer. |
| Protocol adapters | Roadmap only for Ondo, Centrifuge, and Maple. |

Local verification on 2026-07-20:

```text
python -m pytest --cov-fail-under=90
21 passed, 1 warning
engine coverage: 99.33%

python -m ruff check .
All checks passed.

python -m black --check .
15 files would be left unchanged.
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

The screen header always shows either `DATA SOURCE: DEMO DATA` or
`DATA SOURCE: LIVE - <rpc host>`.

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

The function accepts a daily NAV return series. In Phase 1, demo mode uses
synthetic fixture history and live mode uses only config-provided history.
Haircut does not yet estimate historical NAV returns from chain data.

HHI liquidity concentration
HHI_L = sum((S_i / S_total)^2)

Real holder balances require an indexer, subgraph, or Transfer event scan.
Phase 1 generic RPC live mode does not compute live holder concentration.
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
| Demo fixture source |        | ERC-4626 RPC source |
| fixtures/*.json     |        | Web3 + Multicall3   |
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
haircut --demo --export json --output exports
haircut --demo --print-table
```

Keybindings in the TUI:

```text
[1] overview  [D] detail  [R] refresh  [S] export JSON/CSV  [Q] quit
```

## Repository Scope

Haircut is meant to be a credible baseline for RWA risk analytics, not a claim
that every RWA protocol is already integrated. The shipped live adapter is
generic ERC-4626 only. Protocol-specific adapters are tracked in the roadmap
and GitHub issues once their deployed ABIs and mechanics are verified.

See `LIMITATIONS.md` before using output in institutional material.
