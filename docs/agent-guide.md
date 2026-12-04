# Agent Usage Guide

Operational rules and pitfalls for AI agents using `nozk.py` (import name `nozk`).
For the complete API surface (methods, parameters, models, and exceptions), see the auto-generated [API Reference](reference/client.md) (or `src/nozk/` directly).

## Core Contracts

- **Read-only GET API**: Nozk MC Public API supports `GET` only. Trading, transfers, and writes are not supported.
- **Package vs. Import Name**: Install `nozk.py`; import `nozk` (`from nozk import NozkClient, AsyncNozkClient`).
- **Authentication**: Passing no `api_key` reads `NOZK_API_KEY` from the environment. Empty or missing keys raise `ValueError` at initialization.
- **Stateless Execution (1 call = 1 HTTP request)**:
  - No implicit retries and no client-side caching.
  - Only `iter_trades()` and `me.iter_trades()` perform multiple requests (lazy pagination). Always bound iteration with `itertools.islice` or an explicit `break`.

## Rate Limits & Retry Decisions

- Free plan limits: **30 req/min** and **2,000 req/day** (daily reset at 00:00 JST). Server caches responses for 30s; polling 1–2 times per minute is sufficient.
- On HTTP 429, `RateLimitError` is raised immediately with `err.retry_after` (seconds).
  - **Warning**: When the daily limit is exhausted, `err.retry_after` is the number of seconds until 00:00 JST (potentially hours). Never sleep blindly without capping the wait time.
- Prefer `client.market()` (1 request for all listed items) over calling `client.item()` in a loop.

## Common Pitfalls

1. **Reserved keyword `from`**: Use `from_` in `item_history(key, from_=..., to=...)`, `TreasuryPeriod.from_`, and `ParamValue.from_`.
2. **7-day history cap & candle width**: `item_history()` allows at most 7 days per request (earliest `2026-09-01T00:00:00Z`). The server picks candle width from the window length (`<=60m`: 1m, `<=6h`: 5m, `<=24h`: 15m, `<=7d`: 2h). If splitting ranges longer than 7 days, a shorter trailing chunk will have finer candle resolution.
3. **Arrears units**: `tax_arrears` and `rent_arrears` in `Property` are **days overdue**, not currency amounts.
4. **Timestamps vs. dates**: Datetime fields (`time`, `matures_at`, `reset`) are UTC `datetime`; date-only fields (`date`, `from_`, `to`, `updated`, `moved_in_on`) are JST `datetime.date`.
5. **Stale cache during outages**: Market endpoints may serve stale cached data (`X-Cache: stale`) when the upstream economy service is unavailable. When freshness matters, inspect `meta.is_stale` via `on_response`.

## Structured JSON & Error Branching

All response models are frozen Pydantic v2 models (`model.model_dump()`, `model.model_dump_json()`). Branch on `err.code` (`ErrorCode` StrEnum):

```python
from nozk import ErrorCode, NozkAPIError, NozkClient

with NozkClient() as client:
    try:
        wallet = client.me.wallet()
        print(wallet.model_dump_json())
    except NozkAPIError as err:
        if err.code == ErrorCode.INSUFFICIENT_SCOPE:
            print("API key is missing the `wallet` scope.")
        elif err.code == ErrorCode.RATE_LIMITED:
            print(f"Rate limited; retry_after={err.retry_after}s")
        else:
            raise
```
