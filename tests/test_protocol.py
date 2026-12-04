"""Sans-I/O protocol unit tests (zero network, zero httpx)."""

from __future__ import annotations

import datetime as dt

import pytest

from nozk._codec import (
    RawResponse,
    decode_response,
    format_timestamp,
    parse_rate_limit,
    parse_retry_after,
)
from nozk._endpoints import (
    build_item_history_request,
    build_item_request,
    build_me_trades_request,
    build_params_request,
    build_trades_request,
    build_treasury_flows_request,
)
from nozk._transport import resolve_api_key


def test_format_timestamp_handles_utc_jst_naive_and_microseconds() -> None:
    jst = dt.timezone(dt.timedelta(hours=9))
    assert format_timestamp(dt.datetime(2026, 10, 5, 10, 57, 26, tzinfo=jst)) == (
        "2026-10-05T01:57:26Z"
    )
    assert format_timestamp(dt.datetime(2026, 10, 5, 1, 57, 26)) == "2026-10-05T01:57:26Z"
    assert (
        format_timestamp(dt.datetime(2026, 10, 5, 1, 57, 26, 432545, tzinfo=dt.UTC))
        == "2026-10-05T01:57:26.432545Z"
    )
    assert format_timestamp(" 2026-10-05T00:00:00Z ") == "2026-10-05T00:00:00Z"

    with pytest.raises(ValueError, match="empty"):
        format_timestamp("   ")


def test_path_key_normalization_and_encoding() -> None:
    spec = build_item_request(" bread ")
    assert spec.path == "/v1/items/BREAD"

    # Special characters are percent-encoded so they cannot break URL routing.
    encoded = build_item_request("a/b?c")
    assert encoded.path == "/v1/items/A%2FB%3FC"

    with pytest.raises(ValueError, match="item_key"):
        build_item_request("   ")


def test_structural_guards_only_reject_invalid_structure() -> None:
    with pytest.raises(ValueError, match="before_id"):
        build_trades_request(before_id=123)

    with pytest.raises(ValueError, match="before_id"):
        build_me_trades_request(before_id=123)

    with pytest.raises(ValueError, match="item"):
        build_trades_request(item="  ")

    with pytest.raises(ValueError, match="period"):
        build_treasury_flows_request(period="")

    with pytest.raises(ValueError, match="category"):
        build_params_request(category=" ")

    # Business limits (e.g. limit > 100 or > 7 day range) are NOT blocked client-side (server SSoT).
    spec = build_trades_request(limit=999)
    assert spec.params == (("limit", "999"),)

    history_spec = build_item_history_request(
        "BREAD",
        from_=dt.datetime(2026, 9, 1, tzinfo=dt.UTC),
        to=dt.datetime(2026, 10, 1, tzinfo=dt.UTC),
    )
    assert history_spec.params == (
        ("from", "2026-09-01T00:00:00Z"),
        ("to", "2026-10-01T00:00:00Z"),
    )


def test_header_parsing_case_insensitive_and_defensive() -> None:
    rl = parse_rate_limit(
        {
            "x-ratelimit-limit": "30",
            "X-RateLimit-Remaining": "12",
            "X-RateLimit-Reset": "1791165480",
            "x-ratelimit-limit-day": "2000",
            "X-RateLimit-Remaining-Day": "1500",
        }
    )
    assert rl is not None
    assert rl.limit == 30
    assert rl.remaining == 12
    assert rl.reset == dt.datetime.fromtimestamp(1791165480, tz=dt.UTC)
    assert rl.limit_day == 2000
    assert rl.remaining_day == 1500

    assert parse_rate_limit({"X-RateLimit-Limit": "30"}) is None
    assert (
        parse_rate_limit(
            {
                "X-RateLimit-Limit": "bad",
                "X-RateLimit-Remaining": "1",
                "X-RateLimit-Reset": "1",
                "X-RateLimit-Limit-Day": "1",
                "X-RateLimit-Remaining-Day": "1",
            }
        )
        is None
    )

    assert parse_retry_after({"Retry-After": " 12 "}) == 12
    assert parse_retry_after({"retry-after": "not-an-int"}) is None
    assert parse_retry_after({}) is None


def test_forward_compatibility_ignores_unknown_response_fields() -> None:
    spec = build_item_request("BREAD")
    raw = RawResponse(
        path="/v1/items/BREAD",
        status_code=200,
        headers={"X-Cache": "stale"},
        content=(
            b'{"item_key":"BREAD","name_ja":"\xe3\x83\x91\xe3\x83\xb3","category":"AGRI",'
            b'"price":10.26,"base_price":10.2,"current_stock":5968,"target_stock":6000,'
            b'"stock_pct":99.47,"volume_24h":0,"used_yesterday":0,"change_24h_pct":0.04,'
            b'"high_24h":10.26,"low_24h":10.26,"future_new_field":12345}'
        ),
    )
    item, meta = decode_response(spec, raw)
    assert item.item_key == "BREAD"
    assert meta.is_stale is True


def test_resolve_api_key_prefers_explicit_and_falls_back_to_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NOZK_API_KEY", "nozk_from_env")
    assert resolve_api_key(None) == "nozk_from_env"
    assert resolve_api_key(" nozk_explicit ") == "nozk_explicit"

    monkeypatch.delenv("NOZK_API_KEY", raising=False)
    with pytest.raises(ValueError, match="NOZK_API_KEY"):
        resolve_api_key(None)
    with pytest.raises(ValueError, match="NOZK_API_KEY"):
        resolve_api_key("   ")
