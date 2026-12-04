# API リファレンス

`nozk.py`（インポート名 `nozk`）の公開 API 仕様です。
`NozkClient`（同期）と `AsyncNozkClient`（非同期）は、`close()` / `aclose()` と `with` / `async with` を除き、同一のメソッド名・引数シグネチャを提供します。

---

## クライアント初期化

```python
NozkClient(
    api_key: str | None = None,
    *,
    base_url: str = "https://api.nozk.dev",
    timeout: float = 15.0,
    on_response: Callable[[ResponseMeta], None] | None = None,
    http_client: httpx.Client | None = None,
)
```

`AsyncNozkClient` は `http_client: httpx.AsyncClient | None = None` を受け取ります。

| 引数 | 説明 |
|---|---|
| `api_key` | API キー。省略時は環境変数 `NOZK_API_KEY` を参照。空の場合は `ValueError`。 |
| `base_url` | ベース URL。既定は `"https://api.nozk.dev"`。 |
| `timeout` | リクエストタイムアウト秒数。既定は `15.0`。 |
| `on_response` | 2xx レスポンスごとに `ResponseMeta` を受け取る任意のフック。 |
| `http_client` | 外部管理の `httpx` クライアント。渡した場合、`close()` / `aclose()` では閉じられません。 |

---

## エンドポイント一覧

### 市場・経済（トップレベル）

| メソッド | HTTP | 戻り値 |
|---|---|---|
| `client.market()` | `GET /v1/market` | `list[MarketItem]` |
| `client.item(item_key)` | `GET /v1/items/{item_key}` | `ItemDetail` |
| `client.item_history(item_key, *, from_=None, to=None)` | `GET /v1/items/{item_key}/history` | `list[PriceCandle]` |
| `client.trades(*, item=None, limit=None, before=None, before_id=None)` | `GET /v1/trades` | `list[Trade]` |
| `client.iter_trades(*, item=None, page_size=100)` | `GET /v1/trades`（複数ページ） | `Iterator[Trade]` / `AsyncIterator[Trade]` |
| `client.indices_history(*, days=None)` | `GET /v1/indices/history` | `list[IndexPoint]` |
| `client.summary()` | `GET /v1/summary` | `MarketSummary` |
| `client.rankings()` | `GET /v1/rankings` | `list[RankingEntry]` |
| `client.treasury_flows(*, period=None)` | `GET /v1/treasury/flows` | `TreasuryFlows` |
| `client.params(*, category=None)` | `GET /v1/params` | `GameParams` |

### 仮想通貨 (`client.crypto`)

| メソッド | HTTP | 戻り値 |
|---|---|---|
| `client.crypto.list()` | `GET /v1/crypto` | `list[CryptoCoin]` |
| `client.crypto.get(code)` | `GET /v1/crypto/{code}` | `CryptoCoinDetail` |
| `client.crypto.candles(code, *, limit=None)` | `GET /v1/crypto/{code}/candles` | `list[CryptoCandle]` |

### キー所有者のデータ (`client.me`)

| メソッド | HTTP | 必要スコープ | 戻り値 |
|---|---|---|---|
| `client.me.get()` | `GET /v1/me` | なし | `Me` |
| `client.me.warehouse()` | `GET /v1/me/warehouse` | `warehouse` | `Warehouse` |
| `client.me.wallet()` | `GET /v1/me/wallet` | `wallet` | `Wallet` |
| `client.me.trades(*, limit=None, before=None, before_id=None)` | `GET /v1/me/trades` | `trades` | `list[Trade]` |
| `client.me.iter_trades(*, page_size=100)` | `GET /v1/me/trades`（複数ページ） | `trades` | `Iterator[Trade]` / `AsyncIterator[Trade]` |
| `client.me.property()` | `GET /v1/me/property` | `property` | `Property` |

---

## 引数の仕様と注意点

- **銘柄キー・仮想通貨コード**（`item_key`, `item`, `code`）: 前後空白を除去し大文字に正規化して送信します。空文字は `ValueError`。
- **日時引数**（`from_`, `to`, `before`）: `datetime` または ISO 8601 文字列を受け付けます。タイムゾーン付き `datetime` は UTC の `Z` 形式に変換され、ナイーブ `datetime` は UTC として扱われます。マイクロ秒がある場合は保持されます。
- **`item_history` の区間**: サーバー上限は 1 リクエスト 7 日間（`2026-09-01T00:00:00Z` 以降）。足の幅は区間長によりサーバーが決定します（60 分以下=1 分足、6 時間以下=5 分足、24 時間以下=15 分足、7 日以下=2 時間足）。ライブラリは自動分割を行いません。
- **`before_id`**: `before` と同時指定が必須です。`before` なしで渡すと `ValueError`。
- **`period`**: `"this_week"` / `"last_week"` / `"last_month"`（省略時はサーバー既定 `"this_week"`）。
- **数値上限チェック**: `limit`・`days`・期間上限などのビジネス制約はサーバー側で検証されます。

---

## レスポンスモデル

すべてのモデルは `NozkModel`（Pydantic v2、`frozen=True`, `extra="ignore"`, `populate_by_name=True`）を継承しています。
ネストしたコレクションはすべて不変の `tuple`、日時は UTC の `datetime`、日付のみフィールドは日本時間の `date` として返ります。
`model.model_dump()` / `model.model_dump_json()` で辞書や JSON へ変換できます。

### メタデータ

- **`RateLimit`**: `limit: int`, `remaining: int`, `reset: datetime`, `limit_day: int`, `remaining_day: int`
- **`ResponseMeta`**: `path: str`, `status_code: int`, `is_stale: bool`, `rate_limit: RateLimit | None`

### 市場・経済

- **`MarketItem`**: `item_key: str`, `name_ja: str`, `category: str`, `price: float`, `current_stock: int`, `target_stock: int`, `stock_pct: float | None`, `volume_24h: int`, `used_yesterday: int`, `change_24h_pct: float | None`
- **`ItemDetail`** (`MarketItem` を継承): `base_price: float`, `high_24h: float`, `low_24h: float`
- **`PriceCandle`**: `time: datetime`, `open: float`, `high: float`, `low: float`, `close: float`, `volume: int`
- **`Trade`**: `id: int`, `time: datetime`, `item_key: str`, `name_ja: str`, `side: Literal["BUY", "SELL"]`, `qty: int`, `unit_price: float`, `total: int`
- **`IndexPoint`**: `date: date`, `cpi: float`, `market: float`
- **`MarketSummary`**: `money_supply: int`, `week_issued: int`, `week_destroyed: int`, `sink_ratio: float | None`, `gini: float`, `cpi: float | None`, `market_index: float | None`
- **`RankingEntry`**: `rank: int`, `name: str`, `balance: int`, `assets: int`
- **`TreasuryFlows`**: `balance: int`, `period: TreasuryPeriod`, `periods: tuple[TreasuryPeriod, ...]`, `inflow: tuple[TreasuryFlowItem, ...]`, `outflow: tuple[TreasuryFlowItem, ...]`
  - `TreasuryPeriod`: `key: str`, `label: str`, `from_: date`（JSON キー `from`）, `to: date`
  - `TreasuryFlowItem`: `code: str`, `label: str`, `group: str`, `group_label: str`, `amount: int`, `count: int`, `people: int`, `rows: tuple[TreasuryFlowRow, ...]`
  - `TreasuryFlowRow`: `title: str`, `meta: str`, `amount: int`, `rest: bool`

### ゲーム設定値

- **`GameParams`**: `groups: tuple[ParamGroup, ...]`, `categories: tuple[ParamCategory, ...]`
  - `row(row_id: str) -> ParamRow | None`: 安定した行 ID（例: `"money.transfer_fee"`）から行を検索します。
  - `rows_by_id() -> dict[str, ParamRow]`: 全行を `{row.id: row}` 辞書として返します。
- **`ParamRow`**: `id: str`, `label: str`, `updated: date | None`, `text: str`, `values: tuple[ParamValue, ...]`, `licenses: tuple[LicenseRef, ...]`, `table: ParamTable | None`
- **`ParamValue`**: `name: str | None`, `bound: Literal["max", "min"] | None`, `of: str | None`, `value: float | None`, `from_: float | None`（JSON キー `from`）, `to: float | None`, `unit: str | None`, `per: str | None`, `item: str | None`, `limit: ParamValue | None`
- **`ParamSection`**: `heading: str | None`, `rows: tuple[ParamRow, ...]`, `ranks: tuple[LicenseRank, ...]`
- **`LicenseRank`**: `rank: str`, `price: int`, `licenses: tuple[LicenseRef, ...]`, `note: str | None`

### 仮想通貨

- **`CryptoCoin`**: `code: str`, `name: str`, `state: Literal["open", "reserving", "halted"]`, `price: int`, `change_24h_pct: float`
- **`CryptoCoinDetail`** (`CryptoCoin` を継承): `volume_24h: int`, `outstanding: float`, `supply: float`
- **`CryptoCandle`**: `time: datetime`, `open: int`, `high: int`, `low: int`, `close: int`, `volume: int`

### キー所有者のデータ

- **`Me`**: `name: str | None`, `plan: str`, `scopes: tuple[str, ...]`
- **`Warehouse`**: `total: int`, `items: tuple[WarehouseItem, ...]`
  - `WarehouseItem`: `item_key: str`, `name_ja: str`, `qty: int`, `price: float`, `value: int`
- **`Wallet`**: `balance: int`, `deposits: tuple[Deposit, ...]`, `bonds: tuple[Bond, ...]`, `total: int`
  - `Deposit`: `principal: int`, `rate_bp_weekly: int`, `matures_at: datetime`
  - `Bond`: `series: str`, `principal: int`, `rate_bp_weekly: int`, `matures_at: datetime`
- **`Property`**: `land: Land`, `rooms: tuple[Room, ...]`, `corp: CorpAffiliation | None`, `team: TeamAffiliation | None`
  - `Land`: `count: int`, `daily_tax_total: int`, `by_kind: tuple[LandKindCount, ...]`, `claims: tuple[LandClaim, ...]`
  - `LandClaim`: `kind: str`, `purchase_price: int`, `daily_tax: int`, `tax_arrears: int`, `status: Literal["ACTIVE", "DELINQUENT"]`
  - `Room`: `name: str`, `rent_per_day: int | None`, `rent_arrears: int`, `moved_in_on: date | None`
  - `CorpAffiliation`: `name: str`, `role: Literal["REPRESENTATIVE", "OFFICER", "MEMBER"]`
  - `TeamAffiliation`: `name: str`, `role: Literal["LEADER", "OFFICER", "MEMBER"]`

---

## 例外とエラーコード

```text
NozkError
├── NozkConnectionError     # ネットワーク障害・タイムアウト
├── NozkResponseError       # 非 JSON または期待スキーマ不整合 (status_code)
└── NozkAPIError            # API エラー (status_code, code, message, retry_after, rate_limit)
    ├── AuthenticationError # 401: UNAUTHORIZED, INVALID_API_KEY
    ├── ScopeError          # 403: INSUFFICIENT_SCOPE
    ├── NotFoundError       # 404: ITEM_NOT_FOUND, COIN_NOT_FOUND, NOT_FOUND
    ├── BadRequestError     # 400 / 422: VALIDATION, RANGE_TOO_WIDE, RANGE_OUT_OF_BOUNDS
    ├── RateLimitError      # 429: RATE_LIMITED
    └── UpstreamError       # 502 / 503: UPSTREAM_ERROR, UPSTREAM_UNAVAILABLE
```

すべての `NozkAPIError` は以下の属性を持ちます。

| 属性 | 型 | 説明 |
|---|---|---|
| `status_code` | `int` | HTTP ステータスコード |
| `code` | `ErrorCode \| str` | 既知コードは `ErrorCode`（`StrEnum`）、未知コードは生文字列 |
| `message` | `str` | サーバーが返したエラーメッセージ |
| `retry_after` | `int \| None` | `Retry-After` ヘッダーの秒数（日次制限超過時は JST 0:00 までの秒数） |
| `rate_limit` | `RateLimit \| None` | エラーレスポンスに付与されたレート制限ヘッダー |
