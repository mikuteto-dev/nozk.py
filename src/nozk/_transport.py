"""Thin stateless HTTP execution adapters built on `httpx` (Sync & Async)."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import TypeVar

import httpx

from nozk._codec import RawResponse, RequestSpec, decode_response
from nozk.errors import NozkConnectionError
from nozk.models._base import ResponseMeta

T = TypeVar("T")

DEFAULT_BASE_URL = "https://api.nozk.dev"
DEFAULT_TIMEOUT = 15.0
API_KEY_ENV_VAR = "NOZK_API_KEY"

ResponseHook = Callable[[ResponseMeta], None]


def resolve_api_key(api_key: str | None) -> str:
    """Resolve the API key from explicit argument or `NOZK_API_KEY` environment variable."""
    raw = api_key if api_key is not None else os.environ.get(API_KEY_ENV_VAR)
    cleaned = raw.strip() if raw is not None else ""
    if not cleaned:
        raise ValueError(
            f"API key is required. Pass `api_key=...` or set the `{API_KEY_ENV_VAR}` "
            "environment variable."
        )
    return cleaned


def _build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}{path}"


def _auth_headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }


class SyncTransport:
    """Stateless synchronous HTTP executor for `RequestSpec`."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        on_response: ResponseHook | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = resolve_api_key(api_key)
        self._base_url = base_url.rstrip("/")
        self._on_response = on_response
        self._owns_client = http_client is None
        self._client = http_client if http_client is not None else httpx.Client(timeout=timeout)

    def send(self, spec: RequestSpec[T]) -> T:
        url = _build_url(self._base_url, spec.path)
        try:
            response = self._client.get(
                url,
                params=spec.params,
                headers=_auth_headers(self._api_key),
            )
        except httpx.HTTPError as exc:
            raise NozkConnectionError(f"Failed to connect to {url}: {exc}") from exc

        raw = RawResponse(
            path=spec.path,
            status_code=response.status_code,
            headers=response.headers,
            content=response.content,
        )
        data, meta = decode_response(spec, raw)
        if self._on_response is not None:
            self._on_response(meta)
        return data

    def close(self) -> None:
        if self._owns_client:
            self._client.close()


class AsyncTransport:
    """Stateless asynchronous HTTP executor for `RequestSpec`."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        on_response: ResponseHook | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = resolve_api_key(api_key)
        self._base_url = base_url.rstrip("/")
        self._on_response = on_response
        self._owns_client = http_client is None
        self._client = (
            http_client if http_client is not None else httpx.AsyncClient(timeout=timeout)
        )

    async def send(self, spec: RequestSpec[T]) -> T:
        url = _build_url(self._base_url, spec.path)
        try:
            response = await self._client.get(
                url,
                params=spec.params,
                headers=_auth_headers(self._api_key),
            )
        except httpx.HTTPError as exc:
            raise NozkConnectionError(f"Failed to connect to {url}: {exc}") from exc

        raw = RawResponse(
            path=spec.path,
            status_code=response.status_code,
            headers=response.headers,
            content=response.content,
        )
        data, meta = decode_response(spec, raw)
        if self._on_response is not None:
            self._on_response(meta)
        return data

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()
