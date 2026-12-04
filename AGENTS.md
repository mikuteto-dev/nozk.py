# AGENTS.md

Instructions for AI coding agents modifying this repository (`nozk.py`).
For agents *using* this library in external projects, see [`docs/agent-guide.md`](./docs/agent-guide.md) and the auto-generated docs site (`mkdocs.yml`).

## Source of Truth for Architecture

Module layering, Sans-I/O boundaries, model immutability, and Sync/Async symmetry are enforced directly as executable tests in [`tests/test_architecture.py`](./tests/test_architecture.py). Read that file before adding modules or changing imports.

## Verification Commands

Run all checks before finishing any change:

```bash
uv run ruff format --check .
uv run ruff check .
uv run pyright
uv run pytest
```

Run live OpenAPI drift checks when changing endpoints, query params, or error codes:

```bash
uv run pytest -m contract
```

## Repository Rules

1. **Strict DAG & Sans-I/O**: Never import `httpx` in `models/*`, `errors.py`, `_codec.py`, or `_endpoints.py`. Register any new source module in `MODULE_LAYERS` in `tests/test_architecture.py`.
2. **Sync / Async Symmetry**: Any public method added or changed on `NozkClient`, `CryptoResource`, or `MeResource` must have an exact signature mirror on `AsyncNozkClient`, `AsyncCryptoResource`, or `AsyncMeResource`.
3. **No Implicit State Machines**: Do not add client-side caches, hidden retry loops, or mutable state on client/transport instances.
4. **No Type Ignores**: Keep `pyright` (`strict` mode) at 0 errors without `# type: ignore` or `# pyright: ignore`.
5. **Single Source of Truth for Docs**: API reference pages are auto-generated from docstrings and type annotations via `mkdocstrings`. Keep docstrings accurate and verify with `uv run --group docs mkdocs build --strict` when changing public APIs or docs.
6. **Never Commit Secrets**: Never store `NOZK_API_KEY` values in repository files, tests, or fixtures.
