# 実用レシピ

`nozk.py` を使う上でよく登場するパターン集です。

## 認証とライフサイクル

`NozkClient` / `AsyncNozkClient` は引数なしで環境変数 `NOZK_API_KEY` を読み込みます。接続プールを確実に解放するため、`with` / `async with` 構文の利用を推奨します。

```python
from nozk import NozkClient

with NozkClient() as client:  # 環境変数 NOZK_API_KEY を参照
    me = client.me.get()
    print(me.name, me.scopes)
```

## 相場監視（ポーリング）

Nozk API は読み取り専用の REST API（GET のみ）で、サーバー側でレスポンスを **30 秒間キャッシュ**します。
全銘柄の価格を監視したい場合は、銘柄ごとに `item()` を連打せず 1 リクエストで全銘柄が取れる `market()` を 1 分に 1〜2 回呼ぶのが効率的です。

```python
from nozk import NozkClient

with NozkClient() as client:
    items = client.market()
    top_movers = sorted(
        (i for i in items if i.change_24h_pct is not None),
        key=lambda i: abs(i.change_24h_pct or 0.0),
        reverse=True,
    )
    for item in top_movers[:5]:
        print(f"{item.item_key}: {item.price}G ({item.change_24h_pct:+.2f}%)")
```

## 価格履歴の取得 (`item_history`)

開始・終了時刻は `datetime`（タイムゾーン付きなら UTC へ自動変換、ナイーブなら UTC 扱い）または ISO 8601 文字列で指定します。
Python 予約語 `from` との衝突を避けるため、開始時刻の引数名は `from_` です。

```python
from datetime import UTC, datetime, timedelta
from nozk import NozkClient

end = datetime.now(UTC)
start = end - timedelta(hours=24)

with NozkClient() as client:
    candles = client.item_history("BREAD", from_=start, to=end)
    for bar in candles[-5:]:
        print(bar.time, bar.open, bar.high, bar.low, bar.close, bar.volume)
```

!!! warning "7 日上限とローソク足幅"
    1 リクエストで指定できる区間は最大 7 日間（`2026-09-01T00:00:00Z` 以降）です。
    足の幅は区間長からサーバーが決定します（60 分以下=1 分足、6 時間以下=5 分足、24 時間以下=15 分足、7 日以下=2 時間足）。端数区間で足幅が変わる罠を避けるため、ライブラリは自動分割を行いません。

## 約定の遅延ページ送り (`iter_trades`)

`trades()` / `me.trades()` は常に 1 リクエストのみ送信します。過去へ遡って取得したい場合は遅延イテレータ `iter_trades()` / `me.iter_trades()` を使います。`before`（マイクロ秒精度）と `before_id` の複合カーソルを自動で繋ぎ、`break` や `islice` で止めた時点で通信も止まります。

```python
from itertools import islice
from nozk import NozkClient

with NozkClient() as client:
    latest_250 = list(islice(client.iter_trades(item="BREAD", page_size=100), 250))
    print(f"取得件数: {len(latest_250)}")
```

## ゲーム設定値の ID 引き (`params`)

`/v1/params` は階層が深いため、`GameParams.row(row_id)` で安定した行 ID から直接取り出せます。

```python
from nozk import NozkClient

with NozkClient() as client:
    params = client.params(category="money")
    fee = params.row("money.transfer_fee")
    if fee is not None:
        print(fee.label, fee.text, fee.values[0].value, fee.values[0].unit)
```

## レート制限残回数と `X-Cache: stale` の監視

`on_response` フックを渡すと、成功レスポンスごとに不変の `ResponseMeta` を受け取れます。

```python
from nozk import NozkClient, ResponseMeta


def log_meta(meta: ResponseMeta) -> None:
    if meta.is_stale:
        print(f"[stale] {meta.path}: サーバー障害時のキャッシュ値です")
    if meta.rate_limit is not None:
        rl = meta.rate_limit
        print(f"quota: {rl.remaining}/{rl.limit} (day: {rl.remaining_day}/{rl.limit_day})")


with NozkClient(on_response=log_meta) as client:
    client.market()
```

## エラーハンドリングと明示的リトライ

ライブラリは暗黙のリトライ待機を行いません。`RateLimitError` などの例外を受け取り、呼び出し側で上限付きのリトライ判断を行います。

```python
import time
from nozk import AuthenticationError, ErrorCode, NotFoundError, NozkClient, RateLimitError

with NozkClient() as client:
    try:
        item = client.item("BREAD")
    except NotFoundError as err:
        print(f"未上場または存在しない銘柄: {err.code}")
    except AuthenticationError as err:
        if err.code == ErrorCode.INVALID_API_KEY:
            print("API キーが無効または失効済みです")
        else:
            print("Authorization ヘッダーの形式を確認してください")
    except RateLimitError as err:
        # 日次上限超過時は retry_after が数時間になるため、上限チェックを入れる
        if err.retry_after is not None and err.retry_after <= 60:
            time.sleep(err.retry_after)
        else:
            raise
```

## テスト時のモック注入 (`http_client`)

外部の `httpx.Client` / `httpx.AsyncClient` を `http_client` 引数で渡せるため、`httpx.MockTransport` を使って通信なしの単体テストを簡単に書けます。

```python
import httpx
from nozk import NozkClient

transport = httpx.MockTransport(
    lambda _req: httpx.Response(
        200,
        json={"name": "tester", "plan": "free", "scopes": ["wallet"]},
    )
)

with httpx.Client(transport=transport) as raw_http:
    client = NozkClient(api_key="nozk_dummy", http_client=raw_http)
    assert client.me.get().name == "tester"
```
