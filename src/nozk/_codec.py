"""Sans-I/O protocol codec: request specs, header parsing, JSON decoding, and error mapping.

This module intentionally has zero dependency on `httpx` or any I/O library.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import TYPE_CHECKING, Generic, TypeVar

from pydantic import TypeAdapter, ValidationError

from nozk.errors import (
    AuthenticationError,
    BadRequestError,
    ErrorCode,
    NotFoundError,
    NozkAPIError,
    NozkResponseError,
    RateLimitError,
    ScopeError,
    UpstreamError,
)
from nozk.models._base import NozkModel, RateLimit, ResponseMeta

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

T = TypeVar("T")

_ERROR_CLASS_BY_CODE: dict[ErrorCode, type[NozkAPIError]] = {
    ErrorCode.UNAUTHORIZED: AuthenticationError,
    ErrorCode.INVALID_API_KEY: AuthenticationError,
    ErrorCode.INSUFFICIENT_SCOPE: ScopeError,
    ErrorCode.ITEM_NOT_FOUND: NotFoundError,
    ErrorCode.COIN_NOT_FOUND: NotFoundError,
    ErrorCode.NOT_FOUND: NotFoundError,
    ErrorCode.VALIDATION: BadRequestError,
    ErrorCode.RANGE_TOO_WIDE: BadRequestError,
    ErrorCode.RANGE_OUT_OF_BOUNDS: BadRequestError,
    ErrorCode.RATE_LIMITED: RateLimitError,
    ErrorCode.UPSTREAM_ERROR: UpstreamError,
    ErrorCode.UPSTREAM_UNAVAILABLE: UpstreamError,
}

_ERROR_CLASS_BY_STATUS: dict[int, type[NozkAPIError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    403: ScopeError,
    404: NotFoundError,
    422: BadRequestError,
    429: RateLimitError,
    502: UpstreamError,
    503: UpstreamError,
}


class _RawItemsEnvelope(NozkModel):
    """Internal envelope matching Nozk list responses (`{"items": [...]}`)."""

    items: list[object]


class _ErrorBody(NozkModel):
    code: str
    message: str


class _ErrorEnvelope(NozkModel):
    error: _ErrorBody


@dataclass(frozen=True, slots=True)
class RequestSpec(Generic[T]):
    """Immutable Sans-I/O description of a single GET request and its decoder."""

    path: str
    params: tuple[tuple[str, str], ...]
    decoder: Callable[[bytes], T]


@dataclass(frozen=True, slots=True)
class RawResponse:
    """Immutable Sans-I/O representation of an HTTP response."""

    path: str
    status_code: int
    headers: Mapping[str, str]
    content: bytes


def make_model_decoder(model: type[T]) -> Callable[[bytes], T]:
    """Build a pure bytes-to-model decoder for a single-object endpoint."""
    adapter: TypeAdapter[T] = TypeAdapter(model)
    return adapter.validate_json


def make_items_decoder(item_model: type[T]) -> Callable[[bytes], list[T]]:
    """Build a pure bytes-to-list decoder for a `{"items": [...]}` list endpoint."""
    item_adapter: TypeAdapter[T] = TypeAdapter(item_model)

    def _decode(raw: bytes) -> list[T]:
        envelope = _RawItemsEnvelope.model_validate_json(raw)
        return [item_adapter.validate_python(entry) for entry in envelope.items]

    return _decode


def format_timestamp(value: dt.datetime | str) -> str:
    """Format a datetime (or ISO string) into UTC ISO 8601 with trailing `Z`.

    Naive datetimes are treated as UTC per the Nozk API contract.
    Microsecond precision is preserved when non-zero (required for trade cursors).
    """
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Timestamp string must not be empty.")
        return cleaned

    aware = value.replace(tzinfo=dt.UTC) if value.tzinfo is None else value.astimezone(dt.UTC)
    return aware.isoformat().replace("+00:00", "Z")


def _lower_headers(headers: Mapping[str, str]) -> dict[str, str]:
    return {k.lower(): v for k, v in headers.items()}


def parse_rate_limit(headers: Mapping[str, str]) -> RateLimit | None:
    """Parse `X-RateLimit-*` response headers into a `RateLimit`, or `None` if absent."""
    lowered = _lower_headers(headers)
    required = (
        "x-ratelimit-limit",
        "x-ratelimit-remaining",
        "x-ratelimit-reset",
        "x-ratelimit-limit-day",
        "x-ratelimit-remaining-day",
    )
    if not all(key in lowered for key in required):
        return None
    try:
        reset_unix = int(lowered["x-ratelimit-reset"])
        return RateLimit(
            limit=int(lowered["x-ratelimit-limit"]),
            remaining=int(lowered["x-ratelimit-remaining"]),
            reset=dt.datetime.fromtimestamp(reset_unix, tz=dt.UTC),
            limit_day=int(lowered["x-ratelimit-limit-day"]),
            remaining_day=int(lowered["x-ratelimit-remaining-day"]),
        )
    except (ValueError, OverflowError, OSError):
        return None


def parse_retry_after(headers: Mapping[str, str]) -> int | None:
    """Parse integer seconds from `Retry-After`, returning `None` if missing or non-numeric."""
    lowered = _lower_headers(headers)
    raw = lowered.get("retry-after")
    if raw is None:
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def parse_response_meta(raw: RawResponse) -> ResponseMeta:
    """Extract per-response metadata (`rate_limit`, `is_stale`) from a `RawResponse`."""
    lowered = _lower_headers(raw.headers)
    is_stale = lowered.get("x-cache", "").strip().lower() == "stale"
    return ResponseMeta(
        path=raw.path,
        status_code=raw.status_code,
        is_stale=is_stale,
        rate_limit=parse_rate_limit(lowered),
    )


def decode_error(raw: RawResponse, *, rate_limit: RateLimit | None) -> NozkAPIError:
    """Decode an HTTP >= 400 response into the matching `NozkAPIError` subclass.

    Raises `NozkResponseError` if the error body is not valid structured JSON.
    """
    try:
        envelope = _ErrorEnvelope.model_validate_json(raw.content)
    except ValidationError as exc:
        raise NozkResponseError(
            f"Invalid or non-JSON error body for HTTP {raw.status_code} on {raw.path}.",
            status_code=raw.status_code,
        ) from exc

    parsed_code: ErrorCode | str
    try:
        parsed_code = ErrorCode(envelope.error.code)
    except ValueError:
        parsed_code = envelope.error.code

    exc_cls: type[NozkAPIError]
    if isinstance(parsed_code, ErrorCode) and parsed_code in _ERROR_CLASS_BY_CODE:
        exc_cls = _ERROR_CLASS_BY_CODE[parsed_code]
    else:
        exc_cls = _ERROR_CLASS_BY_STATUS.get(raw.status_code, NozkAPIError)

    return exc_cls(
        status_code=raw.status_code,
        code=parsed_code,
        message=envelope.error.message,
        retry_after=parse_retry_after(raw.headers),
        rate_limit=rate_limit,
    )


def decode_response(spec: RequestSpec[T], raw: RawResponse) -> tuple[T, ResponseMeta]:
    """Decode a `RawResponse` according to `spec`, raising structured errors on failure."""
    meta = parse_response_meta(raw)
    if raw.status_code >= 400:
        raise decode_error(raw, rate_limit=meta.rate_limit)

    try:
        data = spec.decoder(raw.content)
    except ValidationError as exc:
        raise NozkResponseError(
            f"Failed to parse response for {raw.path}: {exc}",
            status_code=raw.status_code,
        ) from exc

    return data, meta
