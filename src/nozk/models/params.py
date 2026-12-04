"""Game parameter models returned by `GET /v1/params`."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field

from nozk.models._base import NozkModel

ParamBound = Literal["max", "min"]


class ParamGroup(NozkModel):
    """Top-level parameter group (e.g. `life`, `trade`)."""

    id: str
    name: str


class LicenseRef(NozkModel):
    """Reference to a game license (`id`, `name`)."""

    id: str
    name: str


class ParamValue(NozkModel):
    """Structured numeric value or range inside a parameter row."""

    name: str | None = None
    bound: ParamBound | None = None
    of: str | None = None
    value: float | None = None
    from_: float | None = Field(default=None, alias="from")
    to: float | None = None
    unit: str | None = None
    per: str | None = None
    item: str | None = None
    limit: ParamValue | None = None


class ParamTableRow(NozkModel):
    """Single row in a tabular game parameter."""

    label: str
    values: tuple[ParamValue | str | int | float | None, ...]


class ParamTable(NozkModel):
    """Tabular representation used for complex parameter rows (e.g. casino caps)."""

    corner: str
    columns: tuple[str, ...]
    rows: tuple[ParamTableRow, ...]


class ParamRow(NozkModel):
    """Single parameter entry identified by a stable `id` (e.g. `money.transfer_fee`)."""

    id: str
    label: str
    updated: dt.date | None = None
    text: str
    values: tuple[ParamValue, ...] = ()
    licenses: tuple[LicenseRef, ...] = ()
    table: ParamTable | None = None


class LicenseRank(NozkModel):
    """License rank tier definition."""

    rank: str
    price: int
    licenses: tuple[LicenseRef, ...] = ()
    note: str | None = None


class ParamSection(NozkModel):
    """Section within a parameter category."""

    heading: str | None = None
    rows: tuple[ParamRow, ...] = ()
    ranks: tuple[LicenseRank, ...] = ()


class ParamCategory(NozkModel):
    """Parameter category (e.g. `money`, `land`, `exchange`)."""

    id: str
    group: str
    name: str
    sections: tuple[ParamSection, ...] = ()


class GameParams(NozkModel):
    """Game configuration parameters returned by `GET /v1/params`."""

    groups: tuple[ParamGroup, ...] = ()
    categories: tuple[ParamCategory, ...] = ()

    def row(self, row_id: str) -> ParamRow | None:
        """Look up a parameter row by its stable `id` (e.g. `'money.transfer_fee'`)."""
        for category in self.categories:
            for section in category.sections:
                for row in section.rows:
                    if row.id == row_id:
                        return row
        return None

    def rows_by_id(self) -> dict[str, ParamRow]:
        """Return a fresh dict mapping every `row.id` to its `ParamRow`."""
        return {
            row.id: row
            for category in self.categories
            for section in category.sections
            for row in section.rows
        }


ParamValue.model_rebuild()
