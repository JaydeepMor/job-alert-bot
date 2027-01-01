"""Command line entry point: `python -m job_alert_bot <command>`."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections import Counter

from . import __version__
from .config import load_blocklist, load_companies, load_sources
from .http import HttpClient
from .pipeline import run

log = logging.getLogger("job_alert_bot")


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def cmd_validate(_: argparse.Namespace) -> int:
    companies = load_companies()
    sources = load_sources()
    load_blocklist()
    by_ats = Counter(c.ats for c in companies.companies)
    print(
        f"config OK: {len(companies.companies)} company boards {dict(by_ats)}, feeds: "
        f"{', '.join(f'{k}={"on" if v.enabled else "off"}' for k, v in sources.feeds.items())}"
    )
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    companies, sources, blocklist = load_companies(), load_sources(), load_blocklist()
    dsn = os.environ.get("SUPABASE_DB_URL")
    if not args.dry_run and not dsn:
        log.error("SUPABASE_DB_URL is not set (use --dry-run to collect without saving)")
        return 2
    if args.max_minutes:
        sources.settings.run_deadline_minutes = args.max_minutes

    only = set(args.only) if args.only else None
    with HttpClient(min_interval=sources.settings.min_interval_seconds) as http:
        if args.dry_run:
            result = run(http, companies, sources, blocklist, only)
            _print_summary(result, args.json)
            return 0 if result.status != "failed" else 1

        from .store import Store  # imported lazily so --dry-run needs no database driver

        with Store(dsn) as store:
            from datetime import UTC, datetime

            run_id = store.begin_run(datetime.now(UTC))
            try:
                result = run(http, companies, sources, blocklist, only)
                saved = store.save_jobs(result.jobs, result.started_at)
                full = [r.source_key for r in result.reports if r.status == "ok" and r.full_snapshot]
                closed = store.close_missing(full, result.started_at)
                maintenance = store.maintain(sources.settings.max_age_days)
                totals = {**result.totals(), "saved": saved, "closed": closed, **maintenance}
                store.finish_run(run_id, result.finished_at or datetime.now(UTC), result.status, totals, result.reports)
            except Exception as exc:
                log.exception("collector run failed")
                store.fail_run(run_id, datetime.now(UTC), f"{type(exc).__name__}: {exc}")
                return 1
    _print_summary(result, args.json, extra=totals)
    return 0 if result.status != "failed" else 1


def _print_summary(result, as_json: bool, extra: dict | None = None) -> None:
    totals = {**result.totals(), **(extra or {})}
    if as_json:
        print(json.dumps({"status": result.status, "totals": totals}, indent=2, default=str))
        return
    print(f"\nstatus={result.status} " + " ".join(f"{k}={v}" for k, v in totals.items()))
    failed = [r for r in result.reports if r.status != "ok"]
    for r in failed:
        print(f"  {r.status:8} {r.source_key}: {r.error}")
    countries = Counter(c for job in result.jobs for c in job.match_countries)
    categories = Counter(job.category for job in result.jobs)
    print("  by country:", dict(countries.most_common(12)), "| remote unspecified:", sum(j.remote_unspecified for j in result.jobs))
    print("  by category:", dict(categories.most_common()))


def cmd_migrate(args: argparse.Namespace) -> int:
    from .migrate import apply

    dsn = os.environ.get("SUPABASE_DB_URL")
    if not dsn:
        log.error("SUPABASE_DB_URL is not set")
        return 2
    applied = apply(dsn, dry_run=args.dry_run)
    print(f"{'would apply' if args.dry_run else 'applied'}: {applied or 'nothing'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="job_alert_bot", description="Job Alert Bot aggregator")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate-config", help="check config/*.yml").set_defaults(func=cmd_validate)

    collect = sub.add_parser("collect", help="fetch jobs from every source and save them")
    collect.add_argument("--dry-run", action="store_true", help="fetch and process, but do not write to the database")
    collect.add_argument("--only", nargs="*", help="limit to these source keys or types, e.g. greenhouse:stripe remoteok")
    collect.add_argument("--max-minutes", type=int, help="override the run time limit")
    collect.add_argument("--json", action="store_true", help="print the summary as JSON")
    collect.set_defaults(func=cmd_collect)

    migrate = sub.add_parser("migrate", help="apply database migrations")
    migrate.add_argument("--dry-run", action="store_true")
    migrate.set_defaults(func=cmd_migrate)

    args = parser.parse_args(argv)
    _setup_logging(args.verbose)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
