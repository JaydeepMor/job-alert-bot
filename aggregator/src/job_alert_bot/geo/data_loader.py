"""Loads the bundled GeoNames-derived lookup tables once per process."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources


@dataclass(frozen=True)
class GeoData:
    countries: dict[str, dict[str, str]]
    country_by_name: dict[str, str]
    admin1: dict[str, list[list[str]]]
    cities: dict[str, list[list]]


@lru_cache(maxsize=1)
def geo_data() -> GeoData:
    raw = resources.files("job_alert_bot.geo").joinpath("data/geo.json.gz").read_bytes()
    data = json.loads(gzip.decompress(raw))
    from .text import fold  # local import to avoid a cycle

    by_name = {fold(info["name"]): code for code, info in data["countries"].items()}
    by_name.update({info["iso3"].lower(): code for code, info in data["countries"].items() if info.get("iso3")})
    return GeoData(
        countries=data["countries"],
        country_by_name=by_name,
        admin1=data["admin1"],
        cities=data["cities"],
    )
