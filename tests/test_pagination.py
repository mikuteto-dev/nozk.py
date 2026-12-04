"""Tests for lazy cursor pagination on `iter_trades` and `me.iter_trades`."""

from __future__ import annotations

from itertools import islice
from typing import Any

import httpx
import pytest

from nozk import AsyncNozkClient, NozkClient


def _trade_row(trade_id: int, time_str: str) -> dict[str, Any]:
    return {
        "id": trade_id,
        "time": time_str,
        "item_key": "BREAD",
        "name_ja": "パン",
        "side": "BUY",
        "qty": 10,
        "unit_price": 10.26,
        "total": 103,
    }


def _make_paged_transport(
    pages: list[list[dict[str, Any]]],
    seen: list[httpx.Request],
) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        idx = len(seen) - 1
        items = pages[idx] if idx < len(pages) else []
        return httpx.Response(200, json={"items": items})

    return httpx.MockTransport(handler)


def test_iter_trades_sync_chains_microsecond_cursor_and_stops_on_short_page() -> None:
    pages = [
        [
            _trade_row(103, "2026-10-05T01:57:26.432545Z"),
            _trade_row(102, "2026-10-05T01:57:25.123109Z"),
        ],
        [
            _trade_row(101, "2026-10-05T01:57:25.123109Z"),
        ],
    ]
    seen: list[httpx.Request] = []
    with httpx.Client(transport=_make_paged_transport(pages, seen)) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        trades = list(client.iter_trades(item="bread", page_size=2))

    assert [t.id for t in trades] == [103, 102, 101]
    assert len(seen) == 2
    assert dict(seen[0].url.params) == {"item": "BREAD", "limit": "2"}
    assert dict(seen[1].url.params) == {
        "item": "BREAD",
        "limit": "2",
        "before": "2026-10-05T01:57:25.123109Z",
        "before_id": "102",
    }


def test_iter_trades_sync_stops_immediately_on_early_break() -> None:
    pages = [
        [_trade_row(10, "2026-10-05T01:00:00Z"), _trade_row(9, "2026-10-05T00:59:00Z")],
        [_trade_row(8, "2026-10-05T00:58:00Z")],
    ]
    seen: list[httpx.Request] = []
    with httpx.Client(transport=_make_paged_transport(pages, seen)) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        first_two = list(islice(client.iter_trades(page_size=2), 2))

    assert [t.id for t in first_two] == [10, 9]
    assert len(seen) == 1  # Never requested page 2!


async def test_me_iter_trades_async_handles_exact_multiple_then_empty_page() -> None:
    pages = [
        [_trade_row(50, "2026-10-05T01:00:00.000001Z")],
        [],
    ]
    seen: list[httpx.Request] = []
    async with httpx.AsyncClient(transport=_make_paged_transport(pages, seen)) as raw_http:
        client = AsyncNozkClient(api_key="nozk_test", http_client=raw_http)
        trades = [t async for t in client.me.iter_trades(page_size=1)]

    assert [t.id for t in trades] == [50]
    assert len(seen) == 2
    assert seen[0].url.path == "/v1/me/trades"
    assert dict(seen[1].url.params) == {
        "limit": "1",
        "before": "2026-10-05T01:00:00.000001Z",
        "before_id": "50",
    }


def test_iter_trades_rejects_non_positive_page_size() -> None:
    seen: list[httpx.Request] = []
    with httpx.Client(transport=_make_paged_transport([], seen)) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(ValueError, match="page_size"):
            list(client.iter_trades(page_size=0))
        with pytest.raises(ValueError, match="page_size"):
            list(client.me.iter_trades(page_size=-5))
