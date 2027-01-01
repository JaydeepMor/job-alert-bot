#!/usr/bin/env python3
"""Check company job boards before adding them to config/companies.yml.

Each line of the input file is: <ats> <board> <Company name>
For every board it fetches the public job list once and reports how many jobs it
has and how many would be kept (IT role in a covered country).

Usage (from the repo root, with the aggregator venv):
  aggregator/.venv/bin/python scripts/probe_boards.py candidates.txt [--yaml out.yml] [--min-kept 1]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "aggregator" / "src"))

from job_alert_bot.config import Blocklist
from job_alert_bot.http import HttpClient
from job_alert_bot.pipeline import run_source
from job_alert_bot.sources import BOARD_SOURCES


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidates", type=Path)
    parser.add_argument("--yaml", type=Path, help="write passing boards as companies.yml entries")
    parser.add_argument("--min-kept", type=int, default=1)
    args = parser.parse_args()

    rows = []
    for line in args.candidates.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(maxsplit=2)
        if len(parts) == 3 and not line.startswith("#"):
            rows.append(tuple(parts))

    blocklist = Blocklist()
    with HttpClient(retries=1, min_interval=0.5) as http:

        def probe(row: tuple[str, str, str]):
            ats, board, name = row
            source = BOARD_SOURCES[ats](http, company=name, board=board)
            report, jobs = run_source(source, blocklist, max_age_days=30)
            countries = Counter(c for j in jobs for c in j.match_countries if c in {"IN", "US", "GB", "DE", "AE", "NZ", "RU"})
            return row, report, countries

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(probe, rows))

    passing = []
    seen_names: set[str] = set()
    for (ats, board, name), report, countries in results:
        mark = "OK " if report.status == "ok" and report.kept >= args.min_kept else "-- "
        print(
            f"{mark}{ats:16} {board:32} fetched={report.fetched:<5} kept={report.kept:<5} {dict(countries.most_common(5))} {report.error or ''}"
        )
        if mark == "OK " and name.lower() not in seen_names:
            passing.append((ats, board, name, report.kept))
            seen_names.add(name.lower())

    print(f"\n{len(passing)} of {len(rows)} boards passed")
    if args.yaml:
        lines = []
        for ats, board, name, kept in sorted(passing, key=lambda r: r[2].lower()):
            safe = name.replace('"', "'")
            lines.append(f'  - {{ name: "{safe}", ats: {ats}, board: "{board}" }}  # {kept} jobs kept when checked')
        args.yaml.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
