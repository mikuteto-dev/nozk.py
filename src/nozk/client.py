"""Public synchronous and asynchronous clients for the Nozk MC Public API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from nozk._endpoints import (
    build_indices_history_request,
    build_item_history_request,
    build_item_request,
    build_market_request,
    build_params_request,
    build_rankings_request,
    build_summary_request,
    build_trades_request,
    build_treasury_flows_request,
    next_trade_cursor,
)
from nozk._resources import (
    AsyncCryptoResource,
    AsyncMeResource,
    CryptoResource,
    MeResource,
)
from nozk._transport import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    AsyncTransport,
    ResponseHook,
    SyncTransport,
    resolve_api_key,
)

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import AsyncIterator, Iterator
    from types import TracebackType

    import httpx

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
    from nozk.models.params import GameParams


class NozkClient:
    """Stateless synchronous client for the Nozk MC Public API.

    Each method performs exactly one HTTP GET request (except `iter_trades` and
    `me.iter_trades`, which lazily paginate using `(before, before_id)` cursors).
    No implicit retries or client-side caches are performed.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        on_response: ResponseHook | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._transport = SyncTransport(
            api_key=resolve_api_key(api_key),
            base_url=base_url,
            timeout=timeout,
            on_response=on_response,
            http_client=http_client,
        )
        self.crypto = CryptoResource(self._transport)
        self.me = MeResource(self._transport)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying `httpx.Client` if owned by this instance."""
        self._transport.close()

    def market(self) -> list[MarketItem]:
        """List current prices and stock for all listed items (`GET /v1/market`)."""
        return self._transport.send(build_market_request())

    def item(self, item_key: str) -> ItemDetail:
        """Fetch detailed quote and 24h stats for one item (`GET /v1/items/{item_key}`)."""
        return self._transport.send(build_item_request(item_key))

    def item_history(
        self,
        item_key: str,
        *,
        from_: dt.datetime | str | None = None,
        to: dt.datetime | str | None = None,
    ) -> list[PriceCandle]:
        """Fetch OHLCV price history candles (`GET /v1/items/{item_key}/history`)."""
        return self._transport.send(build_item_history_request(item_key, from_=from_, to=to))

    def trades(
        self,
        *,
        item: str | None = None,
        limit: int | None = None,
        before: dt.datetime | str | None = None,
        before_id: int | None = None,
    ) -> list[Trade]:
        """Fetch one page of recent exchange trades newest-first (`GET /v1/trades`)."""
        return self._transport.send(
            build_trades_request(item=item, limit=limit, before=before, before_id=before_id)
        )

    def iter_trades(
        self,
        *,
        item: str | None = None,
        page_size: int = 100,
    ) -> Iterator[Trade]:
        """Lazily iterate over exchange trades newest-first across pages (`GET /v1/trades`)."""
        if page_size <= 0:
            raise ValueError("page_size must be a positive integer.")
        before: dt.datetime | None = None
        before_id: int | None = None
        while True:
            page = self.trades(
                item=item,
                limit=page_size,
                before=before,
                before_id=before_id,
            )
            yield from page
            cursor = next_trade_cursor(page, page_size=page_size)
            if cursor is None:
                return
            before, before_id = cursor

    def indices_history(self, *, days: int | None = None) -> list[IndexPoint]:
        """Fetch daily CPI and market index history (`GET /v1/indices/history`)."""
        return self._transport.send(build_indices_history_request(days=days))

    def summary(self) -> MarketSummary:
        """Fetch macro economy summary (`GET /v1/summary`)."""
        return self._transport.send(build_summary_request())

    def rankings(self) -> list[RankingEntry]:
        """Fetch top 10 players by total assets (`GET /v1/rankings`)."""
        return self._transport.send(build_rankings_request())

    def treasury_flows(
        self,
        *,
        period: TreasuryPeriodKey | str | None = None,
    ) -> TreasuryFlows:
        """Fetch treasury balance and inflow/outflow breakdown (`GET /v1/treasury/flows`)."""
        return self._transport.send(build_treasury_flows_request(period=period))

    def params(self, *, category: str | None = None) -> GameParams:
        """Fetch game configuration parameters (`GET /v1/params`)."""
        return self._transport.send(build_params_request(category=category))


class AsyncNozkClient:
    """Stateless asynchronous client for the Nozk MC Public API.

    Mirrors `NozkClient` 1:1 with `async` methods and `async with` lifecycle management.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        on_response: ResponseHook | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._transport = AsyncTransport(
            api_key=resolve_api_key(api_key),
            base_url=base_url,
            timeout=timeout,
            on_response=on_response,
            http_client=http_client,
        )
        self.crypto = AsyncCryptoResource(self._transport)
        self.me = AsyncMeResource(self._transport)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying `httpx.AsyncClient` if owned by this instance."""
        await self._transport.aclose()

    async def market(self) -> list[MarketItem]:
        """List current prices and stock for all listed items (`GET /v1/market`)."""
        return await self._transport.send(build_market_request())

    async def item(self, item_key: str) -> ItemDetail:
        """Fetch detailed quote and 24h stats for one item (`GET /v1/items/{item_key}`)."""
        return await self._transport.send(build_item_request(item_key))

    async def item_history(
        self,
        item_key: str,
        *,
        from_: dt.datetime | str | None = None,
        to: dt.datetime | str | None = None,
    ) -> list[PriceCandle]:
        """Fetch OHLCV price history candles (`GET /v1/items/{item_key}/history`)."""
        return await self._transport.send(build_item_history_request(item_key, from_=from_, to=to))

    async def trades(
        self,
        *,
        item: str | None = None,
        limit: int | None = None,
        before: dt.datetime | str | None = None,
        before_id: int | None = None,
    ) -> list[Trade]:
        """Fetch one page of recent exchange trades newest-first (`GET /v1/trades`)."""
        return await self._transport.send(
            build_trades_request(item=item, limit=limit, before=before, before_id=before_id)
        )

    async def iter_trades(
        self,
        *,
        item: str | None = None,
        page_size: int = 100,
    ) -> AsyncIterator[Trade]:
        """Lazily iterate over exchange trades newest-first across pages (`GET /v1/trades`)."""
        if page_size <= 0:
            raise ValueError("page_size must be a positive integer.")
        before: dt.datetime | None = None
        before_id: int | None = None
        while True:
            page = await self.trades(
                item=item,
                limit=page_size,
                before=before,
                before_id=before_id,
            )
            for trade in page:
                yield trade
            cursor = next_trade_cursor(page, page_size=page_size)
            if cursor is None:
                return
            before, before_id = cursor

    async def indices_history(self, *, days: int | None = None) -> list[IndexPoint]:
        """Fetch daily CPI and market index history (`GET /v1/indices/history`)."""
        return await self._transport.send(build_indices_history_request(days=days))

    async def summary(self) -> MarketSummary:
        """Fetch macro economy summary (`GET /v1/summary`)."""
        return await self._transport.send(build_summary_request())

    async def rankings(self) -> list[RankingEntry]:
        """Fetch top 10 players by total assets (`GET /v1/rankings`)."""
        return await self._transport.send(build_rankings_request())

    async def treasury_flows(
        self,
        *,
        period: TreasuryPeriodKey | str | None = None,
    ) -> TreasuryFlows:
        """Fetch treasury balance and inflow/outflow breakdown (`GET /v1/treasury/flows`)."""
        return await self._transport.send(build_treasury_flows_request(period=period))

    async def params(self, *, category: str | None = None) -> GameParams:
        """Fetch game configuration parameters (`GET /v1/params`)."""
        return await self._transport.send(build_params_request(category=category))
