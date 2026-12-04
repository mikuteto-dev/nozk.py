"""Market, items, trades, indices, summary, rankings, and treasury models."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field

from nozk.models._base import NozkModel

TradeSide = Literal["BUY", "SELL"]
TreasuryPeriodKey = Literal["this_week", "last_week", "last_month"]


class MarketItem(NozkModel):
    """Current price and stock entry returned by `GET /v1/market`."""

    item_key: str
    name_ja: str
    category: str
    price: float
    current_stock: int
    target_stock: int
    stock_pct: float | None
    volume_24h: int
    used_yesterday: int
    change_24h_pct: float | None


class ItemDetail(MarketItem):
    """Detailed item quote returned by `GET /v1/items/{item_key}`."""

    base_price: float
    high_24h: float
    low_24h: float


class PriceCandle(NozkModel):
    """OHLCV candlestick bar returned by `GET /v1/items/{item_key}/history`."""

    time: dt.datetime
    open: float
    high: float
    low: float
    close: float
    volume: int


class Trade(NozkModel):
    """Exchange execution record returned by `GET /v1/trades` and `GET /v1/me/trades`."""

    id: int
    time: dt.datetime
    item_key: str
    name_ja: str
    side: TradeSide
    qty: int
    unit_price: float
    total: int


class IndexPoint(NozkModel):
    """Daily CPI and market index entry returned by `GET /v1/indices/history`."""

    date: dt.date
    cpi: float
    market: float


class MarketSummary(NozkModel):
    """Macro economy summary returned by `GET /v1/summary`."""

    money_supply: int
    week_issued: int
    week_destroyed: int
    sink_ratio: float | None
    gini: float
    cpi: float | None
    market_index: float | None


class RankingEntry(NozkModel):
    """Top asset holder entry returned by `GET /v1/rankings`."""

    rank: int
    name: str
    balance: int
    assets: int


class TreasuryPeriod(NozkModel):
    """Inclusive JST date range for treasury flow aggregation."""

    key: str
    label: str
    from_: dt.date = Field(alias="from")
    to: dt.date


class TreasuryFlowRow(NozkModel):
    """Daily or weekly breakdown row within a treasury flow category."""

    title: str
    meta: str
    amount: int
    rest: bool


class TreasuryFlowItem(NozkModel):
    """Aggregated inflow or outflow item in `GET /v1/treasury/flows`."""

    code: str
    label: str
    group: str
    group_label: str
    amount: int
    count: int
    people: int
    rows: tuple[TreasuryFlowRow, ...]


class TreasuryFlows(NozkModel):
    """Treasury balance and inflow/outflow breakdown returned by `GET /v1/treasury/flows`."""

    balance: int
    period: TreasuryPeriod
    periods: tuple[TreasuryPeriod, ...]
    inflow: tuple[TreasuryFlowItem, ...]
    outflow: tuple[TreasuryFlowItem, ...]
