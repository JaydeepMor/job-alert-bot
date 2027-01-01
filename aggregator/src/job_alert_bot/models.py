"""Data shapes passed between sources, the pipeline and the database."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class RawPosting:
    """What a source adapter extracts from one job, before normalisation.

    Only `external_id`, `title`, `company` and `url` are required. Every other
    field may be None when the source does not provide it or its parsing failed.
    """

    external_id: str
    title: str
    company: str
    url: str
    location_texts: list[str] = field(default_factory=list)
    country_hints: list[str] = field(default_factory=list)
    remote: bool | None = None
    work_mode: str | None = None
    posted_at: datetime | None = None
    expires_at: datetime | None = None
    description: str | None = None  # plain text (already converted from HTML)
    employment_type: str | None = None
    salary: str | None = None
    department: str | None = None
    seniority_hint: str | None = None


@dataclass
class Job:
    """A normalised job as stored in the `jobs` table."""

    id: str
    source: str
    source_key: str
    external_id: str
    title: str
    company: str
    url: str
    location: str | None
    countries: list[str]
    match_countries: list[str]
    remote_unspecified: bool
    remote_label: str | None
    work_mode: str
    posted_at: datetime | None
    expires_at: datetime | None
    snippet: str | None
    employment_type: str | None
    salary: str | None
    category: str
    seniority: str | None
    skills: list[str]
    dedupe_key: str
    source_priority: int

    def as_row(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class FieldStats:
    """Counts per field: how often it was filled, empty, or failed to parse."""

    filled: dict[str, int] = field(default_factory=dict)
    failed: dict[str, int] = field(default_factory=dict)

    def record(self, name: str, ok: bool, value: Any) -> None:
        if not ok:
            self.failed[name] = self.failed.get(name, 0) + 1
        elif value not in (None, "", [], {}):
            self.filled[name] = self.filled.get(name, 0) + 1

    def merge(self, other: FieldStats) -> None:
        for name, count in other.filled.items():
            self.filled[name] = self.filled.get(name, 0) + count
        for name, count in other.failed.items():
            self.failed[name] = self.failed.get(name, 0) + count


@dataclass
class SourceReport:
    """Outcome of one source board in one run; saved to `source_runs` for the status page."""

    source: str
    source_key: str
    label: str
    status: str = "ok"  # ok | partial | failed | skipped
    fetched: int = 0
    parsed: int = 0
    kept: int = 0
    dropped_invalid: int = 0
    dropped_not_it: int = 0
    dropped_location: int = 0
    dropped_old: int = 0
    dropped_blocked: int = 0
    duration_ms: int = 0
    error: str | None = None
    full_snapshot: bool = True
    stats: FieldStats = field(default_factory=FieldStats)

    def field_fill(self) -> dict[str, float]:
        if not self.parsed:
            return {}
        names = set(self.stats.filled) | set(self.stats.failed)
        return {n: round(self.stats.filled.get(n, 0) / self.parsed, 3) for n in sorted(names)}
