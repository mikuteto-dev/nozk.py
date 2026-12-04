"""Sans-I/O single source of truth for all 17 Nozk API endpoints and cursor helpers.

This module intentionally has zero dependency on `httpx` or any I/O library.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from urllib.parse import quote

from nozk._codec import (
    RequestSpec,
    format_timestamp,
    make_items_decoder,
    make_model_decoder,
)
from nozk.models.crypto import CryptoCandle, CryptoCoin, CryptoCoinDetail
from nozk.models.market import (
    IndexPoint,
    ItemDetail,
    MarketItem,
    MarketSummary,
    PriceCandle,
    RankingEntry,
    Trade,
    TreasuryFlows,
    TreasuryPeriodKey,
)
from nozk.models.me import Me, Property, Wallet, Warehouse
from nozk.models.params import GameParams

if TYPE_CHECKING:
    import datetime as dt


@dataclass(frozen=True, slots=True)
class EndpointContract:
    """Declarative metadata for OpenAPI drift contract testing."""

    path_template: str
    query_params: frozenset[str] = frozenset()


ENDPOINT_CONTRACTS: tuple[EndpointContract, ...] = (
    EndpointContract("/v1/market"),
    EndpointContract("/v1/items/{item_key}"),
    EndpointContract("/v1/items/{item_key}/history", frozenset({"from", "to"})),
    EndpointContract("/v1/trades", frozenset({"item", "limit", "before", "before_id"})),
    EndpointContract("/v1/indices/history", frozenset({"days"})),
    EndpointContract("/v1/summary"),
    EndpointContract("/v1/rankings"),
    EndpointContract("/v1/treasury/flows", frozenset({"period"})),
    EndpointContract("/v1/params", frozenset({"category"})),
    EndpointContract("/v1/crypto"),
    EndpointContract("/v1/crypto/{code}"),
    EndpointContract("/v1/crypto/{code}/candles", frozenset({"limit"})),
    EndpointContract("/v1/me"),
    EndpointContract("/v1/me/warehouse"),
    EndpointContract("/v1/me/wallet"),
    EndpointContract("/v1/me/trades", frozenset({"limit", "before", "before_id"})),
    EndpointContract("/v1/me/property"),
)

# Pre-built immutable decoders (constructed once at import time).
_DECODE_MARKET = make_items_decoder(MarketItem)
_DECODE_ITEM = make_model_decoder(ItemDetail)
_DECODE_PRICE_CANDLES = make_items_decoder(PriceCandle)
_DECODE_TRADES = make_items_decoder(Trade)
_DECODE_INDICES = make_items_decoder(IndexPoint)
_DECODE_SUMMARY = make_model_decoder(MarketSummary)
_DECODE_RANKINGS = make_items_decoder(RankingEntry)
_DECODE_TREASURY = make_model_decoder(TreasuryFlows)
_DECODE_PARAMS = make_model_decoder(GameParams)
_DECODE_CRYPTO_LIST = make_items_decoder(CryptoCoin)
_DECODE_CRYPTO_DETAIL = make_model_decoder(CryptoCoinDetail)
_DECODE_CRYPTO_CANDLES = make_items_decoder(CryptoCandle)
_DECODE_ME = make_model_decoder(Me)
_DECODE_WAREHOUSE = make_model_decoder(Warehouse)
_DECODE_WALLET = make_model_decoder(Wallet)
_DECODE_PROPERTY = make_model_decoder(Property)


def _normalize_path_key(value: str, *, name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{name} must not be empty.")
    return quote(cleaned.upper(), safe="")


def _build_trade_query(
    *,
    item: str | None = None,
    limit: int | None = None,
    before: dt.datetime | str | None = None,
    before_id: int | None = None,
) -> tuple[tuple[str, str], ...]:
    if before_id is not None and before is None:
        raise ValueError("before_id cannot be specified without before.")

    params: list[tuple[str, str]] = []
    if item is not None:
        cleaned_item = item.strip()
        if not cleaned_item:
            raise ValueError("item must not be empty when specified.")
        params.append(("item", cleaned_item.upper()))
    if limit is not None:
        params.append(("limit", str(limit)))
    if before is not None:
        params.append(("before", format_timestamp(before)))
    if before_id is not None:
        params.append(("before_id", str(before_id)))
    return tuple(params)


# --- Market & Economy endpoints (9) ---


def build_market_request() -> RequestSpec[list[MarketItem]]:
    return RequestSpec(path="/v1/market", params=(), decoder=_DECODE_MARKET)


def build_item_request(item_key: str) -> RequestSpec[ItemDetail]:
    key = _normalize_path_key(item_key, name="item_key")
    return RequestSpec(path=f"/v1/items/{key}", params=(), decoder=_DECODE_ITEM)


def build_item_history_request(
    item_key: str,
    *,
    from_: dt.datetime | str | None = None,
    to: dt.datetime | str | None = None,
) -> RequestSpec[list[PriceCandle]]:
    key = _normalize_path_key(item_key, name="item_key")
    params: list[tuple[str, str]] = []
    if from_ is not None:
        params.append(("from", format_timestamp(from_)))
    if to is not None:
        params.append(("to", format_timestamp(to)))
    return RequestSpec(
        path=f"/v1/items/{key}/history",
        params=tuple(params),
        decoder=_DECODE_PRICE_CANDLES,
    )


def build_trades_request(
    *,
    item: str | None = None,
    limit: int | None = None,
    before: dt.datetime | str | None = None,
    before_id: int | None = None,
) -> RequestSpec[list[Trade]]:
    return RequestSpec(
        path="/v1/trades",
        params=_build_trade_query(item=item, limit=limit, before=before, before_id=before_id),
        decoder=_DECODE_TRADES,
    )


def build_indices_history_request(*, days: int | None = None) -> RequestSpec[list[IndexPoint]]:
    params = (("days", str(days)),) if days is not None else ()
    return RequestSpec(path="/v1/indices/history", params=params, decoder=_DECODE_INDICES)


def build_summary_request() -> RequestSpec[MarketSummary]:
    return RequestSpec(path="/v1/summary", params=(), decoder=_DECODE_SUMMARY)


def build_rankings_request() -> RequestSpec[list[RankingEntry]]:
    return RequestSpec(path="/v1/rankings", params=(), decoder=_DECODE_RANKINGS)


def build_treasury_flows_request(
    *,
    period: TreasuryPeriodKey | str | None = None,
) -> RequestSpec[TreasuryFlows]:
    params: tuple[tuple[str, str], ...] = ()
    if period is not None:
        cleaned = period.strip()
        if not cleaned:
            raise ValueError("period must not be empty when specified.")
        params = (("period", cleaned),)
    return RequestSpec(path="/v1/treasury/flows", params=params, decoder=_DECODE_TREASURY)


def build_params_request(*, category: str | None = None) -> RequestSpec[GameParams]:
    params: tuple[tuple[str, str], ...] = ()
    if category is not None:
        cleaned = category.strip()
        if not cleaned:
            raise ValueError("category must not be empty when specified.")
        params = (("category", cleaned),)
    return RequestSpec(path="/v1/params", params=params, decoder=_DECODE_PARAMS)


# --- Crypto endpoints (3) ---


def build_crypto_list_request() -> RequestSpec[list[CryptoCoin]]:
    return RequestSpec(path="/v1/crypto", params=(), decoder=_DECODE_CRYPTO_LIST)


def build_crypto_detail_request(code: str) -> RequestSpec[CryptoCoinDetail]:
    norm = _normalize_path_key(code, name="code")
    return RequestSpec(path=f"/v1/crypto/{norm}", params=(), decoder=_DECODE_CRYPTO_DETAIL)


def build_crypto_candles_request(
    code: str,
    *,
    limit: int | None = None,
) -> RequestSpec[list[CryptoCandle]]:
    norm = _normalize_path_key(code, name="code")
    params = (("limit", str(limit)),) if limit is not None else ()
    return RequestSpec(
        path=f"/v1/crypto/{norm}/candles",
        params=params,
        decoder=_DECODE_CRYPTO_CANDLES,
    )


# --- Owner (/v1/me) endpoints (5) ---


def build_me_request() -> RequestSpec[Me]:
    return RequestSpec(path="/v1/me", params=(), decoder=_DECODE_ME)


def build_me_warehouse_request() -> RequestSpec[Warehouse]:
    return RequestSpec(path="/v1/me/warehouse", params=(), decoder=_DECODE_WAREHOUSE)


def build_me_wallet_request() -> RequestSpec[Wallet]:
    return RequestSpec(path="/v1/me/wallet", params=(), decoder=_DECODE_WALLET)


def build_me_trades_request(
    *,
    limit: int | None = None,
    before: dt.datetime | str | None = None,
    before_id: int | None = None,
) -> RequestSpec[list[Trade]]:
    return RequestSpec(
        path="/v1/me/trades",
        params=_build_trade_query(limit=limit, before=before, before_id=before_id),
        decoder=_DECODE_TRADES,
    )


def build_me_property_request() -> RequestSpec[Property]:
    return RequestSpec(path="/v1/me/property", params=(), decoder=_DECODE_PROPERTY)


# --- Pagination helper ---


def next_trade_cursor(page: list[Trade], *, page_size: int) -> tuple[dt.datetime, int] | None:
    """Compute the `(before, before_id)` cursor for the next page, or `None` if exhausted."""
    if not page or len(page) < page_size:
        return None
    last = page[-1]
    return (last.time, last.id)
