"""Tests for all 13 API error codes, unknown codes, malformed payloads, and network failures."""

from __future__ import annotations

import httpx
import pytest

from nozk import (
    AsyncNozkClient,
    AuthenticationError,
    BadRequestError,
    ErrorCode,
    NotFoundError,
    NozkAPIError,
    NozkClient,
    NozkConnectionError,
    NozkResponseError,
    RateLimitError,
    ScopeError,
    UpstreamError,
)
from tests.fixtures import SAMPLE_RATE_LIMIT_HEADERS


@pytest.mark.parametrize(
    ("status", "code", "expected_cls"),
    [
        (401, ErrorCode.UNAUTHORIZED, AuthenticationError),
        (401, ErrorCode.INVALID_API_KEY, AuthenticationError),
        (403, ErrorCode.INSUFFICIENT_SCOPE, ScopeError),
        (404, ErrorCode.ITEM_NOT_FOUND, NotFoundError),
        (404, ErrorCode.COIN_NOT_FOUND, NotFoundError),
        (404, ErrorCode.NOT_FOUND, NotFoundError),
        (405, ErrorCode.METHOD_NOT_ALLOWED, NozkAPIError),
        (422, ErrorCode.VALIDATION, BadRequestError),
        (400, ErrorCode.RANGE_TOO_WIDE, BadRequestError),
        (400, ErrorCode.RANGE_OUT_OF_BOUNDS, BadRequestError),
        (429, ErrorCode.RATE_LIMITED, RateLimitError),
        (502, ErrorCode.UPSTREAM_ERROR, UpstreamError),
        (503, ErrorCode.UPSTREAM_UNAVAILABLE, UpstreamError),
    ],
)
def test_all_13_error_codes_map_to_expected_exception(
    status: int,
    code: ErrorCode,
    expected_cls: type[NozkAPIError],
) -> None:
    headers = {**SAMPLE_RATE_LIMIT_HEADERS}
    if status in (429, 503):
        headers["Retry-After"] = "12"

    transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            status,
            json={"error": {"code": code.value, "message": f"msg for {code.value}"}},
            headers=headers,
        )
    )

    with httpx.Client(transport=transport) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(expected_cls) as exc_info:
            client.market()

    err = exc_info.value
    assert err.status_code == status
    assert err.code is code
    assert err.code == code.value
    assert err.message == f"msg for {code.value}"
    assert f"[{code.value}]" in str(err)
    assert err.rate_limit is not None
    assert err.rate_limit.remaining == 29
    if status in (429, 503):
        assert err.retry_after == 12
    else:
        assert err.retry_after is None


def test_unknown_future_error_code_falls_back_by_status_without_crashing() -> None:
    transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            429,
            json={"error": {"code": "FUTURE_PLAN_QUOTA", "message": "Quota exceeded."}},
            headers={"Retry-After": "3600"},
        )
    )
    with httpx.Client(transport=transport) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(RateLimitError) as exc_info:
            client.market()

    assert exc_info.value.code == "FUTURE_PLAN_QUOTA"
    assert exc_info.value.retry_after == 3600


def test_non_json_error_and_invalid_200_payload_raise_response_error() -> None:
    bad_502 = httpx.MockTransport(lambda _req: httpx.Response(502, text="<html>Bad Gateway</html>"))
    with httpx.Client(transport=bad_502) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(NozkResponseError) as exc_info:
            client.market()
        assert exc_info.value.status_code == 502

    bad_200 = httpx.MockTransport(lambda _req: httpx.Response(200, json={"unexpected": True}))
    with httpx.Client(transport=bad_200) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(NozkResponseError) as exc_info:
            client.market()
        assert exc_info.value.status_code == 200


async def test_network_error_raises_connection_error_sync_and_async() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out", request=request)

    transport = httpx.MockTransport(fail)
    with httpx.Client(transport=transport) as raw_http:
        client = NozkClient(api_key="nozk_test", http_client=raw_http)
        with pytest.raises(NozkConnectionError):
            client.summary()

    async with httpx.AsyncClient(transport=transport) as raw_async:
        async_client = AsyncNozkClient(api_key="nozk_test", http_client=raw_async)
        with pytest.raises(NozkConnectionError):
            await async_client.summary()
