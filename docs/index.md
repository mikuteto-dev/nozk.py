# nozk.py

Minecraft 経済サーバー **Nozk MC** 公開 API（`https://api.nozk.dev`）のための、型安全・ステートレスな Python クライアントライブラリです。

- **全 17 エンドポイント対応**: 市場・価格履歴・約定・指数・国庫・設定値・仮想通貨・所有者データ
- **Sync / Async 両対応**: 同一インターフェースの `NozkClient` / `AsyncNozkClient`
- **不変データモデル**: Pydantic v2（`frozen=True`, `extra="ignore"`）+ `py.typed`
- **ステートレス設計**: 1 呼び出し = 1 HTTP リクエスト（自動リトライ・クライアント側キャッシュなし）

## インストール

```bash
uv add nozk.py
```

```bash
pip install nozk.py
```

!!! note "パッケージ名とインポート名"
    インストール名は **`nozk.py`**、Python コード上のインポート名は **`nozk`** です。

## クイックスタート

API キーを環境変数 `NOZK_API_KEY` に設定して実行します（初期化時の引数 `NozkClient("nozk_...")` でも指定可能です）。

=== "同期 (`NozkClient`)"

    ```python
    from nozk import NozkClient

    with NozkClient() as client:
        bread = client.item("BREAD")
        print(f"{bread.name_ja}: {bread.price}G (24h: {bread.change_24h_pct}%)")

        vivo = client.crypto.get("VIVO")
        print(f"{vivo.code}: {vivo.price}G ({vivo.state})")

        wallet = client.me.wallet()
        print(f"残高: {wallet.balance}G / 合計: {wallet.total}G")
    ```

=== "非同期 (`AsyncNozkClient`)"

    ```python
    import asyncio
    from nozk import AsyncNozkClient


    async def main() -> None:
        async with AsyncNozkClient() as client:
            summary, coins = await asyncio.gather(
                client.summary(),
                client.crypto.list(),
            )
            print(f"CPI={summary.cpi}, coins={[c.code for c in coins]}")


    asyncio.run(main())
    ```

## 次のステップ

- 実践的なパターン（ポーリング、約定のページ送り、価格履歴、エラー処理、テスト用モック注入）は [実用レシピ](guides/usage.md) を参照してください。
- 全クラス・メソッド・モデルの詳細は自動生成の [API リファレンス](reference/client.md) を参照してください。
- AI エージェントから利用する際の制約・注意点は [Agent Usage Guide](agent-guide.md) にまとめています。
