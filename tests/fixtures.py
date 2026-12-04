"""Official sample JSON payloads from https://developers.nozk.dev/ for all 17 endpoints."""

from __future__ import annotations

from typing import Any

SAMPLE_RATE_LIMIT_HEADERS: dict[str, str] = {
    "X-RateLimit-Limit": "30",
    "X-RateLimit-Remaining": "29",
    "X-RateLimit-Reset": "1791165480",
    "X-RateLimit-Limit-Day": "2000",
    "X-RateLimit-Remaining-Day": "1999",
}

SAMPLES: dict[str, dict[str, Any]] = {
    "/v1/market": {
        "items": [
            {
                "item_key": "BREAD",
                "name_ja": "パン",
                "category": "AGRI",
                "price": 10.26,
                "current_stock": 5968,
                "target_stock": 6000,
                "volume_24h": 0,
                "used_yesterday": 0,
                "change_24h_pct": 0.04,
                "stock_pct": 99.47,
            },
            {
                "item_key": "IRON_INGOT",
                "name_ja": "鉄インゴット",
                "category": "MINERAL",
                "price": 13.32,
                "current_stock": 2150,
                "target_stock": 3000,
                "volume_24h": 128,
                "used_yesterday": 32,
                "change_24h_pct": 4.19,
                "stock_pct": 71.67,
            },
        ]
    },
    "/v1/items/BREAD": {
        "item_key": "BREAD",
        "name_ja": "パン",
        "category": "AGRI",
        "price": 10.26,
        "current_stock": 5968,
        "target_stock": 6000,
        "volume_24h": 0,
        "used_yesterday": 0,
        "change_24h_pct": 0.04,
        "base_price": 10.2,
        "high_24h": 10.26,
        "low_24h": 10.26,
        "stock_pct": 99.47,
    },
    "/v1/items/BREAD/history": {
        "items": [
            {
                "time": "2026-10-04T00:00:00Z",
                "open": 30.45,
                "high": 30.45,
                "low": 30.45,
                "close": 30.45,
                "volume": 0,
            },
            {
                "time": "2026-10-04T00:15:00Z",
                "open": 30.45,
                "high": 32.8,
                "low": 30.45,
                "close": 32.52,
                "volume": 96,
            },
        ]
    },
    "/v1/trades": {
        "items": [
            {
                "id": 5974,
                "time": "2026-10-05T01:57:26.432545Z",
                "item_key": "WOOL",
                "name_ja": "羊毛",
                "side": "BUY",
                "qty": 32,
                "unit_price": 35.78,
                "total": 1145,
            },
            {
                "id": 5973,
                "time": "2026-10-05T01:57:25.123109Z",
                "item_key": "WOOL",
                "name_ja": "羊毛",
                "side": "SELL",
                "qty": 32,
                "unit_price": 32.52,
                "total": 1040,
            },
        ]
    },
    "/v1/indices/history": {
        "items": [
            {"date": "2026-10-04", "cpi": 125.8697, "market": 145.5658},
            {"date": "2026-10-05", "cpi": 126.7954, "market": 151.2956},
        ]
    },
    "/v1/summary": {
        "money_supply": 48213900,
        "week_issued": 1203400,
        "week_destroyed": 987250,
        "sink_ratio": 0.8204,
        "gini": 0.6123,
        "cpi": 126.7954,
        "market_index": 151.2964,
    },
    "/v1/rankings": {
        "items": [
            {"rank": 1, "name": "kuroneko", "balance": 812400, "assets": 1284500},
            {"rank": 2, "name": "sora77", "balance": 455120, "assets": 1032800},
        ]
    },
    "/v1/treasury/flows": {
        "balance": 5111627,
        "period": {
            "key": "this_week",
            "label": "今週",
            "from": "2026-10-05",
            "to": "2026-10-05",
        },
        "periods": [
            {"key": "this_week", "label": "今週", "from": "2026-10-05", "to": "2026-10-05"},
            {"key": "last_week", "label": "先週", "from": "2026-09-28", "to": "2026-10-04"},
            {"key": "last_month", "label": "9月", "from": "2026-09-01", "to": "2026-09-30"},
        ],
        "inflow": [
            {
                "code": "LAND_TAX",
                "label": "土地税",
                "group": "tax",
                "group_label": "税",
                "amount": 1638,
                "count": 7,
                "people": 2,
                "rows": [{"title": "10/5(月)", "meta": "7件 · 2人", "amount": 1638, "rest": False}],
            }
        ],
        "outflow": [
            {
                "code": "TELEPORT_UPKEEP",
                "label": "国営スポットの維持費",
                "group": "fare",
                "group_label": "国営の転送",
                "amount": 750,
                "count": 1,
                "people": 0,
                "rows": [{"title": "中央駅", "meta": "1回", "amount": 750, "rest": False}],
            }
        ],
    },
    "/v1/params": {
        "groups": [{"id": "life", "name": "暮らし"}],
        "categories": [
            {
                "id": "money",
                "group": "life",
                "name": "お金",
                "sections": [
                    {
                        "heading": None,
                        "ranks": [],
                        "rows": [
                            {
                                "id": "money.transfer_fee",
                                "label": "送金手数料",
                                "updated": "2026-10-12",
                                "text": "送金額の1%",
                                "licenses": [],
                                "table": None,
                                "values": [
                                    {
                                        "name": None,
                                        "bound": None,
                                        "of": "送金額の",
                                        "value": 1,
                                        "from": None,
                                        "to": None,
                                        "unit": "%",
                                        "per": None,
                                        "item": None,
                                        "limit": None,
                                    }
                                ],
                            },
                            {
                                "id": "money.rate",
                                "label": "利子",
                                "updated": None,
                                "text": "定期預金 0.2%/週、国債 0.5%/週",
                                "licenses": [],
                                "table": None,
                                "values": [
                                    {
                                        "name": "定期預金",
                                        "bound": None,
                                        "of": None,
                                        "value": 0.2,
                                        "from": None,
                                        "to": None,
                                        "unit": "%",
                                        "per": "週",
                                        "item": None,
                                        "limit": None,
                                    },
                                    {
                                        "name": "国債",
                                        "bound": None,
                                        "of": None,
                                        "value": 0.5,
                                        "from": None,
                                        "to": None,
                                        "unit": "%",
                                        "per": "週",
                                        "item": None,
                                        "limit": None,
                                    },
                                ],
                            },
                        ],
                    }
                ],
            }
        ],
    },
    "/v1/crypto": {
        "items": [
            {
                "code": "VIVO",
                "name": "Vivox",
                "state": "open",
                "price": 1012,
                "change_24h_pct": 3.45,
            }
        ]
    },
    "/v1/crypto/VIVO": {
        "code": "VIVO",
        "name": "Vivox",
        "state": "open",
        "price": 1012,
        "change_24h_pct": 3.45,
        "volume_24h": 52000,
        "outstanding": 345.12,
        "supply": 1000.0,
    },
    "/v1/crypto/VIVO/candles": {
        "items": [
            {
                "time": "2026-10-26T02:00:00Z",
                "open": 998,
                "high": 1004,
                "low": 995,
                "close": 1000,
                "volume": 3200,
            },
            {
                "time": "2026-10-26T03:00:00Z",
                "open": 1000,
                "high": 1020,
                "low": 990,
                "close": 1012,
                "volume": 4000,
            },
        ]
    },
    "/v1/me": {"name": "kuroneko", "plan": "free", "scopes": ["warehouse", "wallet"]},
    "/v1/me/warehouse": {
        "total": 4995,
        "items": [
            {
                "item_key": "IRON_INGOT",
                "name_ja": "鉄インゴット",
                "qty": 256,
                "price": 13.32,
                "value": 3410,
            },
            {
                "item_key": "BREAD",
                "name_ja": "パン",
                "qty": 154,
                "price": 10.26,
                "value": 1580,
            },
            {
                "item_key": "COPPER_INGOT",
                "name_ja": "銅インゴット",
                "qty": 1,
                "price": 4.84,
                "value": 5,
            },
        ],
    },
    "/v1/me/wallet": {
        "balance": 128400,
        "deposits": [
            {
                "principal": 50000,
                "rate_bp_weekly": 50,
                "matures_at": "2026-10-11T03:00:00Z",
            }
        ],
        "bonds": [],
        "total": 178400,
    },
    "/v1/me/trades": {
        "items": [
            {
                "id": 5871,
                "time": "2026-10-04T08:12:31.204518Z",
                "item_key": "IRON_INGOT",
                "name_ja": "鉄インゴット",
                "side": "SELL",
                "qty": 64,
                "unit_price": 13.21,
                "total": 845,
            }
        ]
    },
    "/v1/me/property": {
        "land": {
            "count": 2,
            "daily_tax_total": 180,
            "by_kind": [{"kind": "PLAYER", "count": 2}],
            "claims": [
                {
                    "kind": "PLAYER",
                    "purchase_price": 28500,
                    "daily_tax": 90,
                    "tax_arrears": 0,
                    "status": "ACTIVE",
                },
                {
                    "kind": "PLAYER",
                    "purchase_price": 28500,
                    "daily_tax": 90,
                    "tax_arrears": 2,
                    "status": "DELINQUENT",
                },
            ],
        },
        "rooms": [
            {
                "name": "国営アパート 3号室",
                "rent_per_day": 50,
                "rent_arrears": 0,
                "moved_in_on": "2026-09-20",
            }
        ],
        "corp": {"name": "黒猫運輸", "role": "REPRESENTATIVE"},
        "team": {"name": "北の村", "role": "MEMBER"},
    },
}
