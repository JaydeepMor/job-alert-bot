#!/usr/bin/env python3
"""Build the compact location lookup used by the aggregator.

Input: files from https://download.geonames.org/export/dump/
  - cities15000.txt (unzipped from cities15000.zip)
  - countryInfo.txt
  - admin1CodesASCII.txt

Output: aggregator/src/job_alert_bot/geo/data/geo.json.gz

GeoNames data is licensed under CC BY 4.0 (https://www.geonames.org/). Keep the
attribution in README.md and on the website when you regenerate this file.

Usage:
  python scripts/build_geo_data.py /path/to/geonames-dir
"""

from __future__ import annotations

import gzip
import json
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "aggregator/src/job_alert_bot/geo/data/geo.json.gz"
MAX_CANDIDATES_PER_NAME = 4


def fold(text: str) -> str:
    """Lowercase and strip accents so "München" and "Munchen" compare equal."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.lower().replace("’", "'").split())


def main(src: Path) -> None:
    countries: dict[str, dict[str, str]] = {}
    for line in (src / "countryInfo.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        iso2, iso3, name, continent = cols[0], cols[1], cols[4], cols[8]
        countries[iso2] = {"name": name, "iso3": iso3, "continent": continent}

    admin1: dict[str, list[list[str]]] = defaultdict(list)
    admin1_names: dict[str, str] = {}
    for line in (src / "admin1CodesASCII.txt").read_text(encoding="utf-8").splitlines():
        code, name, ascii_name, _geoid = line.split("\t")
        cc, a1 = code.split(".", 1)
        admin1_names[code] = ascii_name
        for key in {fold(name), fold(ascii_name)}:
            if key and [cc, a1] not in admin1[key]:
                admin1[key].append([cc, a1])

    cities: dict[str, list[list]] = defaultdict(list)
    with (src / "cities15000.txt").open(encoding="utf-8") as fh:
        for line in fh:
            cols = line.rstrip("\n").split("\t")
            name, ascii_name, cc, a1, pop = cols[1], cols[2], cols[8], cols[10], cols[14]
            population = int(pop or 0)
            for key in {fold(name), fold(ascii_name)}:
                if key:
                    cities[key].append([cc, population, a1])

    compact_cities = {}
    for key, rows in cities.items():
        best: dict[str, list] = {}
        for cc, population, a1 in rows:
            if cc not in best or population > best[cc][1]:
                best[cc] = [cc, population, a1]
        compact_cities[key] = sorted(best.values(), key=lambda r: -r[1])[:MAX_CANDIDATES_PER_NAME]

    data = {
        "source": "GeoNames (https://www.geonames.org/), CC BY 4.0",
        "countries": countries,
        "admin1": dict(admin1),
        "cities": compact_cities,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    OUT.write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
    print(f"countries={len(countries)} admin1={len(admin1)} cities={len(compact_cities)} -> {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
