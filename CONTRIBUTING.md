# Contributing

## Setup

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m black --check .
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check .
python -m black --check .
```

## Adapter Contributions

Protocol adapters must include evidence that the deployed contract ABI and
address were verified. Do not submit adapter code that assumes a protocol is
ERC-4626-compatible without a contract-level check and a mocked regression test.

## Tests

Core math changes need hand-computed fixtures. RPC changes must use mocked
providers in CI; tests should not call public RPC endpoints.
