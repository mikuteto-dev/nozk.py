# nozk.py

Minecraft 経済サーバー **Nozk MC** 公開 API（`https://api.nozk.dev`）の Python クライアントライブラリです。

- **対応 API**: 読み取り専用 REST API（全 17 エンドポイント）
- **実行モデル**: 同期 (`NozkClient`) / 非同期 (`AsyncNozkClient`) 両対応
- **型・モデル**: Pydantic v2 による不変モデル（`py.typed` 同梱）
- **動作特性**: ステートレス（自動リトライ・クライアント側キャッシュなし）
- **対応環境**: Python `>= 3.11` / 依存パッケージ `httpx`, `pydantic`

## インストール

```bash
uv add nozk.py
# または
pip install nozk.py
```

インポート名は **`nozk`** です。

## 認証

API キーは環境変数 `NOZK_API_KEY` に設定するか、クライアント初期化時に渡します。

```bash
export NOZK_API_KEY="nozk_..."
```

```python
from nozk import NozkClient

client = NozkClient()  # 環境変数 NOZK_API_KEY を参照
client = NozkClient("nozk_...")  # 明示指定（環境変数より優先）
```

## クイックスタート

### 同期クライアント

```python
from nozk import NozkClient

with NozkClient() as client:
    # 相場・銘柄
    items = client.market()
    bread = client.item("BREAD")
    print(f"{bread.name_ja}: {bread.price}G (24h: {bread.change_24h_pct}%)")

    # 仮想通貨
    vivo = client.crypto.get("VIVO")
    candles = client.crypto.candles("VIVO", limit=24)

    # 自分のデータ（キーに該当スコープが必要）
    me = client.me.get()
    wallet = client.me.wallet()
    print(f"{me.name}: 残高 {wallet.balance}G / 合計 {wallet.total}G")

    # ゲーム設定値の ID 引き
    params = client.params(category="money")
    fee = params.row("money.transfer_fee")
    if fee is not None:
        print(fee.label, fee.text)
```

### 非同期クライアント

`AsyncNozkClient` は `NozkClient` と同一のメソッド名・引数シグネチャを持ちます。

```python
import asyncio
from nozk import AsyncNozkClient


async def main() -> None:
    async with AsyncNozkClient() as client:
        summary, coins = await asyncio.gather(
            client.summary(),
            client.crypto.list(),
        )
        print(summary.cpi, [c.code for c in coins])


asyncio.run(main())
```

### 約定のページ送り

`trades()` / `me.trades()` は常に 1 リクエストのみ送信します。過去へ遡る場合は遅延イテレータ `iter_trades()` / `me.iter_trades()` を使用します。

```python
from itertools import islice
from nozk import NozkClient

with NozkClient() as client:
    recent_200 = list(islice(client.iter_trades(item="BREAD", page_size=100), 200))
```

### エラーハンドリング

```python
from nozk import (
    AuthenticationError,
    ErrorCode,
    NotFoundError,
    NozkClient,
    RateLimitError,
)

with NozkClient() as client:
    try:
        client.item("UNKNOWN")
    except NotFoundError as err:
        print(err.code, err.message)  # ErrorCode.ITEM_NOT_FOUND
    except RateLimitError as err:
        print(f"retry_after={err.retry_after}s")
    except AuthenticationError as err:
        if err.code == ErrorCode.INVALID_API_KEY:
            print("API キーが無効または失効済みです")
```

### レート制限残回数と `X-Cache: stale` の監視

```python
from nozk import NozkClient, ResponseMeta


def on_response(meta: ResponseMeta) -> None:
    if meta.is_stale:
        print(f"[stale] {meta.path}")
    if meta.rate_limit is not None:
        rl = meta.rate_limit
        print(f"quota: {rl.remaining}/{rl.limit} (day: {rl.remaining_day}/{rl.limit_day})")


with NozkClient(on_response=on_response) as client:
    client.market()
```

## ドキュメント

- **API リファレンス**: [docs/reference.md](https://github.com/mikuteto-dev/nozk.py/blob/main/docs/reference.md) — 全メソッド・引数・レスポンスモデル・例外の詳細
- **AI エージェント向け利用ガイド**: [docs/agent-guide.md](https://github.com/mikuteto-dev/nozk.py/blob/main/docs/agent-guide.md) — エージェント利用時の制約・注意点・JSON 出力パターン
- **Nozk 公式 API ドキュメント**: https://developers.nozk.dev/

## 開発

```bash
uv sync
uv run ruff check .
uv run pyright
uv run pytest
uv run pytest -m contract  # 本番 OpenAPI 仕様との整合テスト
```

## ライセンス

MIT License
