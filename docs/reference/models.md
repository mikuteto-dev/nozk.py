# モデル

すべてのレスポンスモデルは `NozkModel`（Pydantic v2: `frozen=True`, `extra="ignore"`, `populate_by_name=True`）を継承した不変オブジェクトです。

## 基底・メタデータ

::: nozk.models._base
    options:
      show_submodules: false
      members:
        - NozkModel
        - RateLimit
        - ResponseMeta

## 市場・経済

::: nozk.models.market
    options:
      show_submodules: false

## ゲーム設定値

::: nozk.models.params
    options:
      show_submodules: false

## 仮想通貨

::: nozk.models.crypto
    options:
      show_submodules: false

## 所有者データ (`/v1/me`)

::: nozk.models.me
    options:
      show_submodules: false
