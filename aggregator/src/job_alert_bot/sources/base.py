"""Common interface for every job source."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from typing import Any, ClassVar, TypeVar

from ..geo.data_loader import geo_data
from ..geo.regions import COUNTRY_ALIASES
from ..geo.text import fold
from ..http import HttpClient
from ..models import FieldStats, RawPosting

log = logging.getLogger(__name__)
T = TypeVar("T")


class Fields:
    """Reads one field at a time so a broken field never loses the whole job.

    Every call records whether the field was filled, empty or failed, which feeds
    the per-source fill rates on the status page.
    """

    def __init__(self, stats: FieldStats) -> None:
        self.stats = stats

    def get(self, name: str, getter: Callable[[], T], default: T | None = None) -> T | None:
        try:
            value = getter()
        except Exception:  # noqa: BLE001 - any parsing problem only affects this field
            self.stats.record(name, ok=False, value=None)
            return default
        self.stats.record(name, ok=True, value=value)
        return value


class Source(ABC):
    """A job source. Subclasses implement `fetch` (raw items) and `parse` (one item)."""

    type: ClassVar[str]
    label: ClassVar[str]
    priority: ClassVar[int] = 100  # higher wins when the same job appears in several sources
    attribution_url: ClassVar[str | None] = None

    def __init__(self, http: HttpClient, company: str | None = None, board: str | None = None, **options: Any) -> None:
        self.http = http
        self.company = company
        self.board = board
        self.options = options
        self.full_snapshot = True  # set False when only part of the source's jobs is fetched

    @property
    def key(self) -> str:
        return f"{self.type}:{self.board}" if self.board else self.type

    @property
    def display_name(self) -> str:
        return f"{self.company} ({self.label})" if self.company else self.label

    @abstractmethod
    def fetch(self) -> Iterable[Any]:
        """Yield raw job items from the source. Raise FetchError on failure."""

    @abstractmethod
    def parse(self, item: Any, f: Fields) -> RawPosting | None:
        """Turn one raw item into a RawPosting. Use `f.get` for every optional field."""


def country_code(value: object) -> str | None:
    """Convert 'IN', 'ind', 'India', 'United States' or {'name': ...} to an ISO2 code."""
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("name") or value.get("@id") or value.get("addressCountry")
    text = str(value).strip()
    if not text:
        return None
    data = geo_data()
    if len(text) == 2 and text.upper() in data.countries:
        return text.upper()
    key = fold(text)
    if key in data.country_by_name:
        return data.country_by_name[key]
    alias = COUNTRY_ALIASES.get(key) or COUNTRY_ALIASES.get(text.lower())
    return alias


def text_or_none(value: object, limit: int = 200) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text[:limit] or None


def first[U](items: Iterable[U] | None) -> U | None:
    for item in items or ():
        return item
    return None


EMPLOYMENT_TYPES = {
    "full": "Full-time",
    "permanent": "Full-time",
    "regular": "Full-time",
    "vollzeit": "Full-time",
    "part": "Part-time",
    "teilzeit": "Part-time",
    "contract": "Contract",
    "contractor": "Contract",
    "freelance": "Freelance",
    "temporary": "Temporary",
    "temp": "Temporary",
    "fixed": "Temporary",
    "befristet": "Temporary",
    "intern": "Internship",
    "working student": "Working student",
    "werkstudent": "Working student",
    "apprentice": "Apprenticeship",
    "ausbildung": "Apprenticeship",
}


def employment_type(value: object) -> str | None:
    if not value:
        return None
    if isinstance(value, (list, tuple)):
        value = first(value)
        if not value:
            return None
    text = fold(str(value)).replace("_", " ").replace("-", " ")
    for needle, label in EMPLOYMENT_TYPES.items():
        if needle in text:
            return label
    return text_or_none(str(value).replace("_", " ").title(), 40)


def salary_text(minimum: object, maximum: object, currency: object = None, period: object = None) -> str | None:
    def fmt(v: object) -> str | None:
        try:
            number = float(v)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return None
        if number <= 0:
            return None
        return f"{number:,.0f}"

    low, high = fmt(minimum), fmt(maximum)
    if not low and not high:
        return None
    amount = f"{low}–{high}" if low and high and low != high else (low or high)
    parts = [str(currency).upper() if currency else None, amount, f"/ {str(period).lower()}" if period else None]
    return " ".join(p for p in parts if p)[:80]
