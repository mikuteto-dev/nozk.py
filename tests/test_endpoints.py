"""End-to-end tests for all 17 endpoints on both Sync and Async clients via MockTransport."""

from __future__ import annotations

import datetime as dt

import httpx
import pytest
from pydantic import ValidationError

from nozk import AsyncNozkClient, NozkClient, ResponseMeta
from tests.fixtures import SAMPLE_RATE_LIMIT_HEADERS, SAMPLES


def _make_mock_transport(
    seen: list[httpx.Request],
    *,
    extra_headers: dict[str, str] | None = None,
) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        payload = SAMPLES.get(request.url.path)
        assert payload is not None, f"No fixture for path {request.url.path}"
        headers = {**SAMPLE_RATE_LIMIT_HEADERS, **(extra_headers or {})}
        return httpx.Response(200, json=payload, headers=headers)

    return httpx.MockTransport(handler)


def test_all_17_endpoints_sync() -> None:
    seen: list[httpx.Request] = []
    metas: list[ResponseMeta] = []
    transport = _make_mock_transport(seen)

    with httpx.Client(transport=transport) as raw_http:
        client = NozkClient(
            api_key="nozk_test_key",
            on_response=metas.append,
            http_client=raw_http,
        )

        # Market and economy endpoints (9 endpoints)
        market = client.market()
        assert len(market) == 2
        assert market[0].item_key == "BREAD"
        assert market[0].price == 10.26

        bread = client.item("bread")
        assert bread.base_price == 10.2
        assert bread.high_24h == 10.26

        bars = client.item_history(
            "bread",
            from_=dt.datetime(2026, 10, 4, 0, 0, tzinfo=dt.UTC),
            to="2026-10-04T01:00:00Z",
        )
        assert len(bars) == 2
        assert bars[1].volume == 96

        trades = client.trades(item="wool", limit=50)
        assert len(trades) == 2
        assert trades[0].side == "BUY"
        assert trades[0].time.microsecond == 432545

        indices = client.indices_history(days=7)
        assert len(indices) == 2
        assert indices[0].date == dt.date(2026, 10, 4)

        summary = client.summary()
        assert summary.money_supply == 48213900
        assert summary.sink_ratio == 0.8204

        rankings = client.rankings()
        assert rankings[0].name == "kuroneko"

        flows = client.treasury_flows(period="last_week")
        assert flows.balance == 5111627
        assert flows.period.from_ == dt.date(2026, 10, 5)
        assert flows.inflow[0].code == "LAND_TAX"

        params = client.params(category="money")
        fee = params.row("money.transfer_fee")
        assert fee is not None
        assert fee.updated == dt.date(2026, 10, 12)
        assert fee.values[0].value == 1.0
        assert params.row("nonexistent") is None
        assert set(params.rows_by_id().keys()) == {"money.transfer_fee", "money.rate"}

        # Crypto endpoints (3 endpoints)
        coins = client.crypto.list()
        assert coins[0].code == "VIVO"

        vivo = client.crypto.get("vivo")
        assert vivo.outstanding == 345.12

        candles = client.crypto.candles("vivo", limit=48)
        assert len(candles) == 2
        assert candles[1].close == 1012

        # Owner endpoints (5 endpoints)
        me = client.me.get()
        assert me.name == "kuroneko"
        assert me.scopes == ("warehouse", "wallet")

        warehouse = client.me.warehouse()
        assert warehouse.total == 4995
        assert warehouse.items[0].item_key == "IRON_INGOT"

        wallet = client.me.wallet()
        assert wallet.total == 178400
        assert wallet.deposits[0].rate_bp_weekly == 50

        my_trades = client.me.trades(limit=50)
        assert my_trades[0].id == 5871

        prop = client.me.property()
        assert prop.land.count == 2
        assert prop.rooms[0].moved_in_on == dt.date(2026, 9, 20)
        assert prop.corp is not None
        assert prop.corp.role == "REPRESENTATIVE"
        assert prop.team is not None
        assert prop.team.role == "MEMBER"

        # Closing client does not close injected http_client.
        client.close()
        assert not raw_http.is_closed

    assert len(seen) == 17
    assert len(metas) == 17
    for req in seen:
        assert req.headers["Authorization"] == "Bearer nozk_test_key"
        assert req.method == "GET"
    assert all(m.rate_limit is not None and m.rate_limit.remaining == 29 for m in metas)


async def test_all_17_endpoints_async() -> None:
    seen: list[httpx.Request] = []
    metas: list[ResponseMeta] = []
    transport = _make_mock_transport(seen, extra_headers={"X-Cache": "stale"})

    async with httpx.AsyncClient(transport=transport) as raw_http:
        async with AsyncNozkClient(
            api_key="nozk_async_key",
            on_response=metas.append,
            http_client=raw_http,
        ) as client:
            assert (await client.market())[0].item_key == "BREAD"
            assert (await client.item("BREAD")).base_price == 10.2
            assert len(await client.item_history("BREAD")) == 2
            assert len(await client.trades()) == 2
            assert len(await client.indices_history()) == 2
            assert (await client.summary()).gini == 0.6123
            assert (await client.rankings())[0].rank == 1
            assert (await client.treasury_flows()).balance == 5111627
            assert (await client.params()).row("money.rate") is not None
            assert (await client.crypto.list())[0].state == "open"
            assert (await client.crypto.get("VIVO")).supply == 1000.0
            assert len(await client.crypto.candles("VIVO")) == 2
            assert (await client.me.get()).plan == "free"
            assert (await client.me.warehouse()).total == 4995
            assert (await client.me.wallet()).balance == 128400
            assert (await client.me.trades())[0].side == "SELL"
            assert (await client.me.property()).land.daily_tax_total == 180

        assert not raw_http.is_closed

    assert len(seen) == 17
    assert all(m.is_stale for m in metas)


def test_models_are_immutable_at_runtime() -> None:
    seen: list[httpx.Request] = []
    transport = _make_mock_transport(seen)
    with httpx.Client(transport=transport) as raw_http:
        client = NozkClient(api_key="nozk_test_key", http_client=raw_http)
        bread = client.item("BREAD")
        with pytest.raises(ValidationError):
            bread.price = 999.0
