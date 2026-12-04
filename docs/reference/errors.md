# 例外・エラーコード

```text
NozkError
├── NozkConnectionError
├── NozkResponseError
└── NozkAPIError
    ├── AuthenticationError  (401: UNAUTHORIZED, INVALID_API_KEY)
    ├── ScopeError           (403: INSUFFICIENT_SCOPE)
    ├── NotFoundError        (404: ITEM_NOT_FOUND, COIN_NOT_FOUND, NOT_FOUND)
    ├── BadRequestError      (400/422: VALIDATION, RANGE_TOO_WIDE, RANGE_OUT_OF_BOUNDS)
    ├── RateLimitError       (429: RATE_LIMITED)
    └── UpstreamError        (502/503: UPSTREAM_ERROR, UPSTREAM_UNAVAILABLE)
```

::: nozk.errors
    options:
      show_submodules: false
