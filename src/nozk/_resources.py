"""Sub-resources for `/v1/crypto/*` and `/v1/me/*` (Sync & Async)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nozk._endpoints import (
    build_crypto_candles_request,
    build_crypto_detail_request,
    build_crypto_list_request,
    build_me_property_request,
    build_me_request,
    build_me_trades_request,
    build_me_wallet_request,
    build_me_warehouse_request,
    next_trade_cursor,
)

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import AsyncIterator, Iterator

    from nozk._transport import AsyncTransport, SyncTransport
    from nozk.models.crypto import CryptoCandle, CryptoCoin, CryptoCoinDetail
    from nozk.models.market import Trade
    from nozk.models.me import Me, Property, Wallet, Warehouse


class CryptoResource:
    """Synchronous access to `/v1/crypto/*` endpoints."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def list(self) -> list[CryptoCoin]:
        """List all state-issued cryptocurrencies (`GET /v1/crypto`)."""
        return self._transport.send(build_crypto_list_request())

    def get(self, code: str) -> CryptoCoinDetail:
        """Fetch details for a single cryptocurrency (`GET /v1/crypto/{code}`)."""
        return self._transport.send(build_crypto_detail_request(code))

    def candles(self, code: str, *, limit: int | None = None) -> list[CryptoCandle]:
        """Fetch 1-hour OHLCV candles (`GET /v1/crypto/{code}/candles`)."""
        return self._transport.send(build_crypto_candles_request(code, limit=limit))


class AsyncCryptoResource:
    """Asynchronous access to `/v1/crypto/*` endpoints."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def list(self) -> list[CryptoCoin]:
        """List all state-issued cryptocurrencies (`GET /v1/crypto`)."""
        return await self._transport.send(build_crypto_list_request())

    async def get(self, code: str) -> CryptoCoinDetail:
        """Fetch details for a single cryptocurrency (`GET /v1/crypto/{code}`)."""
        return await self._transport.send(build_crypto_detail_request(code))

    async def candles(self, code: str, *, limit: int | None = None) -> list[CryptoCandle]:
        """Fetch 1-hour OHLCV candles (`GET /v1/crypto/{code}/candles`)."""
        return await self._transport.send(build_crypto_candles_request(code, limit=limit))


class MeResource:
    """Synchronous access to `/v1/me/*` authenticated owner endpoints."""

    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    def get(self) -> Me:
        """Fetch the API key owner, plan, and granted scopes (`GET /v1/me`)."""
        return self._transport.send(build_me_request())

    def warehouse(self) -> Warehouse:
        """Fetch warehouse holdings and valuation (`GET /v1/me/warehouse`, scope `warehouse`)."""
        return self._transport.send(build_me_warehouse_request())

    def wallet(self) -> Wallet:
        """Fetch balance, fixed deposits, and bonds (`GET /v1/me/wallet`, scope `wallet`)."""
        return self._transport.send(build_me_wallet_request())

    def trades(
        self,
        *,
        limit: int | None = None,
        before: dt.datetime | str | None = None,
        before_id: int | None = None,
    ) -> list[Trade]:
        """Fetch one page of personal trades (`GET /v1/me/trades`, scope `trades`)."""
        return self._transport.send(
            build_me_trades_request(limit=limit, before=before, before_id=before_id)
        )

    def iter_trades(self, *, page_size: int = 100) -> Iterator[Trade]:
        """Lazily iterate over personal trades newest-first across pages (`GET /v1/me/trades`)."""
        if page_size <= 0:
            raise ValueError("page_size must be a positive integer.")
        before: dt.datetime | None = None
        before_id: int | None = None
        while True:
            page = self.trades(limit=page_size, before=before, before_id=before_id)
            yield from page
            cursor = next_trade_cursor(page, page_size=page_size)
            if cursor is None:
                return
            before, before_id = cursor

    def property(self) -> Property:
        """Fetch owned land, rented rooms, corp, and team (`GET /v1/me/property`)."""
        return self._transport.send(build_me_property_request())


class AsyncMeResource:
    """Asynchronous access to `/v1/me/*` authenticated owner endpoints."""

    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    async def get(self) -> Me:
        """Fetch the API key owner, plan, and granted scopes (`GET /v1/me`)."""
        return await self._transport.send(build_me_request())

    async def warehouse(self) -> Warehouse:
        """Fetch warehouse holdings and valuation (`GET /v1/me/warehouse`, scope `warehouse`)."""
        return await self._transport.send(build_me_warehouse_request())

    async def wallet(self) -> Wallet:
        """Fetch balance, fixed deposits, and bonds (`GET /v1/me/wallet`, scope `wallet`)."""
        return await self._transport.send(build_me_wallet_request())

    async def trades(
        self,
        *,
        limit: int | None = None,
        before: dt.datetime | str | None = None,
        before_id: int | None = None,
    ) -> list[Trade]:
        """Fetch one page of personal trades (`GET /v1/me/trades`, scope `trades`)."""
        return await self._transport.send(
            build_me_trades_request(limit=limit, before=before, before_id=before_id)
        )

    async def iter_trades(self, *, page_size: int = 100) -> AsyncIterator[Trade]:
        """Lazily iterate over personal trades newest-first across pages (`GET /v1/me/trades`)."""
        if page_size <= 0:
            raise ValueError("page_size must be a positive integer.")
        before: dt.datetime | None = None
        before_id: int | None = None
        while True:
            page = await self.trades(limit=page_size, before=before, before_id=before_id)
            for trade in page:
                yield trade
            cursor = next_trade_cursor(page, page_size=page_size)
            if cursor is None:
                return
            before, before_id = cursor

    async def property(self) -> Property:
        """Fetch owned land, rented rooms, corp, and team (`GET /v1/me/property`)."""
        return await self._transport.send(build_me_property_request())
