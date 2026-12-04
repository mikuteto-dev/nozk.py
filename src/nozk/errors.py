"""Structured error codes and exception hierarchy for the Nozk API client."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from nozk.models._base import RateLimit


class ErrorCode(StrEnum):
    """Canonical error codes returned by the Nozk MC Public API."""

    UNAUTHORIZED = "UNAUTHORIZED"
    INVALID_API_KEY = "INVALID_API_KEY"
    INSUFFICIENT_SCOPE = "INSUFFICIENT_SCOPE"
    ITEM_NOT_FOUND = "ITEM_NOT_FOUND"
    COIN_NOT_FOUND = "COIN_NOT_FOUND"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    VALIDATION = "VALIDATION"
    RANGE_TOO_WIDE = "RANGE_TOO_WIDE"
    RANGE_OUT_OF_BOUNDS = "RANGE_OUT_OF_BOUNDS"
    RATE_LIMITED = "RATE_LIMITED"
    UPSTREAM_ERROR = "UPSTREAM_ERROR"
    UPSTREAM_UNAVAILABLE = "UPSTREAM_UNAVAILABLE"


class NozkError(Exception):
    """Base exception for all errors raised by `nozk`."""


class NozkConnectionError(NozkError):
    """Raised when a request fails to reach the server (network error or timeout)."""


class NozkResponseError(NozkError):
    """Raised when the server returns malformed JSON or an unexpected payload schema."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class NozkAPIError(NozkError):
    """Raised when the Nozk API responds with a structured error status.

    Attributes:
        status_code: HTTP status code returned by the API.
        code: `ErrorCode` member if known, or the raw error code string for forward compatibility.
        message: Human-readable message returned by the API.
        retry_after: Suggested wait time in seconds from `Retry-After`, if provided.
        rate_limit: Parsed `X-RateLimit-*` snapshot, if headers were present.
    """

    def __init__(
        self,
        *,
        status_code: int,
        code: ErrorCode | str,
        message: str,
        retry_after: int | None = None,
        rate_limit: RateLimit | None = None,
    ) -> None:
        self.status_code = status_code
        self.code: ErrorCode | str = code
        self.message = message
        self.retry_after = retry_after
        self.rate_limit = rate_limit
        super().__init__(f"[{code}] ({status_code}) {message}")


class AuthenticationError(NozkAPIError):
    """401 error: missing/malformed (`UNAUTHORIZED`) or invalid/revoked (`INVALID_API_KEY`) key."""


class ScopeError(NozkAPIError):
    """403 error: API key lacks the required scope (`INSUFFICIENT_SCOPE`)."""


class NotFoundError(NozkAPIError):
    """404 error: item, coin, or path does not exist."""


class BadRequestError(NozkAPIError):
    """400/422 error: invalid parameters, range > 7 days, or date before 2026-09-01."""


class RateLimitError(NozkAPIError):
    """429 error: per-minute, daily, or IP rate limit exceeded. Inspect `retry_after`."""


class UpstreamError(NozkAPIError):
    """502/503 error: upstream economy service error or unavailability."""
