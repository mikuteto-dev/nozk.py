"""Base immutable model and HTTP response metadata models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NozkModel(BaseModel):
    """Base class for all Nozk API response models.

    All models are deeply immutable (`frozen=True`) and forward-compatible
    with future API field additions (`extra="ignore"`).
    """

    model_config = ConfigDict(
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )


class RateLimit(NozkModel):
    """Rate-limit quota snapshot parsed from `X-RateLimit-*` response headers."""

    limit: int
    """Per-minute request limit (`X-RateLimit-Limit`)."""

    remaining: int
    """Remaining requests in the current 60-second sliding window (`X-RateLimit-Remaining`)."""

    reset: datetime
    """UTC timestamp when the oldest request exits the 60-second window (`X-RateLimit-Reset`)."""

    limit_day: int
    """Daily request limit (`X-RateLimit-Limit-Day`)."""

    remaining_day: int
    """Remaining requests until 00:00 JST (`X-RateLimit-Remaining-Day`)."""


class ResponseMeta(NozkModel):
    """Per-response HTTP metadata delivered to the optional `on_response` hook."""

    path: str
    """Request path, e.g. `/v1/market`."""

    status_code: int
    """HTTP status code returned by the server."""

    is_stale: bool
    """True when `X-Cache: stale` indicates cached data served during an upstream outage."""

    rate_limit: RateLimit | None = None
    """Parsed `X-RateLimit-*` headers, if present on the response."""
