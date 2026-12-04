"""Cryptocurrency models returned by `GET /v1/crypto/*`."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from nozk.models._base import NozkModel

CryptoState = Literal["open", "reserving", "halted"]


class CryptoCoin(NozkModel):
    """Summary quote returned by `GET /v1/crypto`."""

    code: str
    name: str
    state: CryptoState
    price: int
    change_24h_pct: float


class CryptoCoinDetail(CryptoCoin):
    """Detailed coin metrics returned by `GET /v1/crypto/{code}`."""

    volume_24h: int
    outstanding: float
    supply: float


class CryptoCandle(NozkModel):
    """1-hour OHLCV candlestick bar returned by `GET /v1/crypto/{code}/candles`."""

    time: dt.datetime
    open: int
    high: int
    low: int
    close: int
    volume: int
