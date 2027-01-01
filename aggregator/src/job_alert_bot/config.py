"""Loads and validates the YAML files in /config. CI runs the same validation on every pull request."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from .geo.text import fold

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = Path(os.environ.get("JOB_BOT_CONFIG_DIR", REPO_ROOT / "config"))

BoardType = Literal["greenhouse", "lever", "ashby", "smartrecruiters", "workable", "recruitee", "personio", "jsonld"]


class Company(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    ats: BoardType
    board: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$", description="The company's id on the ATS")
    region: Literal["eu"] | None = Field(default=None, description="Lever only: 'eu' for api.eu.lever.co")
    domain: Literal["de", "com"] | None = Field(default=None, description="Personio only: jobs.personio.de or .com")
    pages: list[HttpUrl] = Field(default_factory=list, max_length=20, description="jsonld only: career pages to read")
    enabled: bool = True
    note: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def _check_options(self) -> Company:
        if self.ats == "jsonld":
            if not self.pages:
                raise ValueError("jsonld entries need at least one page URL")
            if any(p.scheme != "https" for p in self.pages):
                raise ValueError("pages must use https")
        elif self.pages:
            raise ValueError("pages is only valid for ats: jsonld")
        if self.region and self.ats != "lever":
            raise ValueError("region is only valid for ats: lever")
        if self.domain and self.ats != "personio":
            raise ValueError("domain is only valid for ats: personio")
        return self


class CompaniesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    companies: list[Company]

    @model_validator(mode="after")
    def _unique(self) -> CompaniesFile:
        seen: set[tuple[str, str]] = set()
        for c in self.companies:
            key = (c.ats, c.board.lower())
            if key in seen:
                raise ValueError(f"duplicate board: {c.ats}/{c.board}")
            seen.add(key)
        return self


class FeedConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    enabled: bool = True
    reason: str | None = None


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_age_days: int = Field(default=30, ge=1, le=90)
    run_deadline_minutes: int = Field(default=18, ge=1, le=60)
    workers: int = Field(default=8, ge=1, le=32)
    min_interval_seconds: float = Field(default=0.35, ge=0.0, le=10.0)


class SourcesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    settings: Settings = Settings()
    feeds: dict[str, FeedConfig]

    @field_validator("feeds")
    @classmethod
    def _known(cls, feeds: dict[str, FeedConfig]) -> dict[str, FeedConfig]:
        from .sources import FEED_SOURCES

        unknown = set(feeds) - set(FEED_SOURCES)
        if unknown:
            raise ValueError(f"unknown feeds: {sorted(unknown)}")
        return feeds


class Blocklist(BaseModel):
    model_config = ConfigDict(extra="forbid")
    companies: list[str] = Field(default_factory=list)
    url_domains: list[str] = Field(default_factory=list)

    def blocks(self, company: str, url: str) -> bool:
        name = fold(company)
        if any(fold(c) == name for c in self.companies):
            return True
        host = url.split("/")[2].lower() if "://" in url else ""
        return any(host == d.lower() or host.endswith("." + d.lower()) for d in self.url_domains)


def _load(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_companies(path: Path | None = None) -> CompaniesFile:
    return CompaniesFile.model_validate(_load(path or CONFIG_DIR / "companies.yml"))


def load_sources(path: Path | None = None) -> SourcesFile:
    return SourcesFile.model_validate(_load(path or CONFIG_DIR / "sources.yml"))


def load_blocklist(path: Path | None = None) -> Blocklist:
    target = path or CONFIG_DIR / "blocklist.yml"
    return Blocklist.model_validate(_load(target)) if target.exists() else Blocklist()
