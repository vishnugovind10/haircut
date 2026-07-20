# Haircut

Institutional RWA allocators can see NAV, token supply, and headline yield, but
redemption risk is usually scattered across vault contracts, withdrawal queues,
oracle prices, and off-chain indexers. `haircut` is an open-source terminal for
quantifying liquidity and redemption risk in tokenized real-world-asset pools:
dynamic haircuts, 1-day NAV VaR, and LP concentration for ERC-4626 vaults,
Centrifuge tranches, Maple syrupUSDC, and Ondo USDY.

> [!CAUTION]
> Not a rating, audit, risk opinion, or investment recommendation. Haircut is
> analytics software. Model parameters are illustrative unless independently
> calibrated by the user.

![Haircut demo terminal](docs/tui-demo.svg)

```mermaid
flowchart LR
    C["Centrifuge API"] -->|"token price, issuance, positions"| E["Risk engine"]
    M["Maple Ethereum RPC"] -->|"ERC-4626 + withdrawal queue"| E
    O["Ondo Ethereum RPC"] -->|"USDY supply + oracle price"| E
    G["Generic ERC-4626 RPC"] -->|"totalAssets, totalSupply, maxRedeem"| E
    H["SQLite NAV history"] -->|"daily returns after 20 observations"| E
    E -->|"haircut / VaR / HHI"| T["Textual terminal"]
    E -->|"JSON / CSV"| X["Export"]
```

## What this demonstrates / what it does not

This repository demonstrates a reproducible risk analytics workflow for
tokenized private-credit and treasury-style pools: pure tested formulas,
protocol-specific data adapters, live endpoint smoke tests, local NAV history
for VaR cold starts, and explicit demo/live source labeling in the terminal.

It does not claim complete redemption assurance. Centrifuge HHI is live because
the public API exposes token positions. Maple HHI is not live until a verified
LP-balance source is added. Ondo USDY redemption liquidity is not publicly
readable through the verified callable surface used here, so the Ondo haircut
uses a documented liquidity proxy. Live VaR only becomes meaningful after the
local history store has enough dated observations.

## Implementation status

| Component | Status | Evidence / boundary |
|---|---|---|
| Risk math: dynamic haircut, parametric VaR, HHI | Implemented | Pure functions with hand-computed tests |
| Demo data mode | Implemented | Synthetic RWA pool fixtures, clearly labeled `DEMO DATA` |
| Generic ERC-4626 adapter | Implemented | Multicall3 reads `totalSupply`, `totalAssets`, `maxRedeem(address)` |
| Centrifuge adapter | Live | Queries `api.centrifuge.io`; live HHI from `tokenInstancePositions` |
| Maple syrupUSDC adapter | Live haircut | Reads syrupUSDC pool and `WithdrawalManagerQueue.totalShares`; HHI unavailable |
| Ondo USDY adapter | Live partial | Reads USDY `totalSupply` and oracle `getPrice`; liquidity term uses a documented proxy |
| Live VaR history | Implemented | SQLite NAV observations; VaR gated until 20 daily observations |
| Live tests | Implemented | `pytest -m live tests/live -q` hits real endpoints, excluded from default CI |
| Exports | Implemented | JSON and CSV metric table export |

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

Run live protocol adapters:

```bash
haircut --protocol centrifuge
haircut --protocol maple --rpc https://ethereum.publicnode.com
haircut --protocol ondo --rpc https://ethereum.publicnode.com
```

Run generic ERC-4626 mode with your own vault config:

```bash
haircut --rpc https://ethereum.publicnode.com --config examples/pools.example.json
```

Export the current metric table without opening the TUI:

```bash
haircut --demo --export both --output exports
```

The terminal header always shows the active data boundary:

```text
DATA SOURCE: DEMO DATA
DATA SOURCE: LIVE - Centrifuge
DATA SOURCE: LIVE - Maple
DATA SOURCE: LIVE - Ondo (partial)
```

## Risk model

```text
Dynamic haircut
H_t = H_base + alpha * (1 - L_available / L_total) + beta * duration_weighted

L_available / L_total is immediate redemption-liquidity ratio in [0, 1].
duration_weighted is weighted-average maturity in years.
Defaults: H_base = 0.02, alpha = 0.30, beta = 0.015.
These defaults are illustrative, not calibrated against observed RWA loss data.

Parametric 1-day NAV VaR
VaR_gamma = mu_dNAV - z_gamma * sigma_dNAV * sqrt(dt)

Live protocol adapters record NAV into a local SQLite store. VaR is reported
only after 20 daily observations; cold starts show insufficient history.

HHI liquidity concentration
HHI_L = sum((S_i / S_total)^2)

Centrifuge HHI uses live indexed token positions. Maple and Ondo do not ship
live HHI in this release.
```

## Verification

Local verification on 2026-07-20:

```text
python -m pytest --cov-fail-under=90
26 passed, 3 deselected, 1 warning
engine coverage: 94.23%

python -m ruff check .
All checks passed.

python -m black --check .
25 files would be left unchanged.

python -m pytest -m live tests/live -q
3 passed, 1 warning
```

Live smoke evidence is recorded in
[docs/phase2-live-validation.md](docs/phase2-live-validation.md). The
Centrifuge query and response shape are documented in
[docs/centrifuge-adapter.md](docs/centrifuge-adapter.md).

## Protocol boundaries

| Protocol | Live data used | What remains unavailable |
|---|---|---|
| Centrifuge | Token issuance, token price, outstanding redeem shares, token positions | Same-block cash redemption guarantee |
| Maple syrupUSDC | ERC-4626 pool state, asset balance, withdrawal queue shares | LP-level HHI until a verified holder source exists |
| Ondo USDY | Token supply and oracle price | Public redemption-liquidity state; HHI is structurally out of scope |
| Generic ERC-4626 | `totalSupply`, `totalAssets`, `maxRedeem(address)` | Holder concentration and protocol-specific queue mechanics |

Read [LIMITATIONS.md](LIMITATIONS.md) before using output in diligence,
portfolio monitoring, or institutional materials.

## Repository map

- `haircut_cli/engine/risk_math.py`: pure formulas and normalized metric rows.
- `haircut_cli/engine/adapters`: Centrifuge, Maple, Ondo, and GraphQL adapter code.
- `haircut_cli/engine/rpc_client.py`: generic ERC-4626 Multicall3 reader.
- `haircut_cli/engine/history_store.py`: local SQLite NAV observations for VaR.
- `haircut_cli/app.py` and `haircut_cli/ui`: Textual/Rich terminal interface.
- `fixtures`: synthetic demo pools.
- `tests`: unit tests, recorded fixtures, and live-marked endpoint tests.
- `docs`: adapter notes, validation evidence, and generated terminal image.

## Roadmap and contributing

The roadmap is in [ROADMAP.md](ROADMAP.md). Current open work includes Ondo
liquidity proxy refinement, Maple LP-balance verification, real NAV backfill
sources, alerting hooks, and contributor-friendly fixture/export docs. Start
with [CONTRIBUTING.md](CONTRIBUTING.md), and read [SECURITY.md](SECURITY.md)
before reporting a vulnerability.

## Citing this work

Use the repository's [CITATION.cff](CITATION.cff) metadata or GitHub's **Cite
this repository** button. The citation describes analytics software and does
not imply audit assurance, investment suitability, or production deployment
approval.

## Sources

- [Centrifuge API documentation](https://docs.centrifuge.io/developer/centrifuge-api/) - public GraphQL endpoint and schema exploration.
- [Maple Syrup addresses](https://syrup.gitbook.io/syrup/technical-resources/addresses) - syrupUSDC pool and WithdrawalManagerQueue addresses.
- [Maple WithdrawalManagerQueue documentation](https://docs.maple.finance/technical-resources/withdrawal-managers/withdrawal-manager-queue) - queue model and request processing boundary.
- [Ondo USDY source repository](https://github.com/ondoprotocol/usdy) - USDY protocol source context.
- [Ondo USDY oracle on Etherscan](https://etherscan.io/address/0xa0219aa5b31e65bc920b5b6dfb8edf0988121de0) - verified oracle address used by the partial adapter.

## Author

Vishnu Govind - [GitHub](https://github.com/vishnugovind10) |
[Medium](https://medium.com/@vishnugovind10) |
[LinkedIn](https://www.linkedin.com/in/vishnu-govind)

MIT licensed.
