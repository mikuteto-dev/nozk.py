"""Authenticated owner models returned by `GET /v1/me/*`."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from nozk.models._base import NozkModel

LandClaimStatus = Literal["ACTIVE", "DELINQUENT"]
CorpRole = Literal["REPRESENTATIVE", "OFFICER", "MEMBER"]
TeamRole = Literal["LEADER", "OFFICER", "MEMBER"]


class Me(NozkModel):
    """API key owner identity and scopes returned by `GET /v1/me`."""

    name: str | None
    plan: str
    scopes: tuple[str, ...]


class WarehouseItem(NozkModel):
    """Single item holding inside `GET /v1/me/warehouse`."""

    item_key: str
    name_ja: str
    qty: int
    price: float
    value: int


class Warehouse(NozkModel):
    """Owner warehouse valuation and holdings returned by `GET /v1/me/warehouse`."""

    total: int
    items: tuple[WarehouseItem, ...]


class Deposit(NozkModel):
    """Active fixed-term deposit entry inside `GET /v1/me/wallet`."""

    principal: int
    rate_bp_weekly: int
    matures_at: dt.datetime


class Bond(NozkModel):
    """Active government bond entry inside `GET /v1/me/wallet`."""

    series: str
    principal: int
    rate_bp_weekly: int
    matures_at: dt.datetime


class Wallet(NozkModel):
    """Owner cash balance, deposits, and bonds returned by `GET /v1/me/wallet`."""

    balance: int
    deposits: tuple[Deposit, ...]
    bonds: tuple[Bond, ...]
    total: int


class LandKindCount(NozkModel):
    """Land claim count grouped by `kind`."""

    kind: str
    count: int


class LandClaim(NozkModel):
    """Single owned land claim inside `GET /v1/me/property`."""

    kind: str
    purchase_price: int
    daily_tax: int
    tax_arrears: int
    status: LandClaimStatus


class Land(NozkModel):
    """Summary and list of owned land claims."""

    count: int
    daily_tax_total: int
    by_kind: tuple[LandKindCount, ...]
    claims: tuple[LandClaim, ...]


class Room(NozkModel):
    """Rented room entry inside `GET /v1/me/property`."""

    name: str
    rent_per_day: int | None
    rent_arrears: int
    moved_in_on: dt.date | None


class CorpAffiliation(NozkModel):
    """Corporation membership and role."""

    name: str
    role: CorpRole


class TeamAffiliation(NozkModel):
    """Team membership and role."""

    name: str
    role: TeamRole


class Property(NozkModel):
    """Owned land, rented rooms, corp, and team returned by `GET /v1/me/property`."""

    land: Land
    rooms: tuple[Room, ...]
    corp: CorpAffiliation | None
    team: TeamAffiliation | None
