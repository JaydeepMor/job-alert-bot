"""Runs every source, normalises and filters their jobs, and produces per-source reports."""

from __future__ import annotations

import logging
import re
import time
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from .classify import classify
from .config import Blocklist, CompaniesFile, SourcesFile
from .geo import resolve_locations
from .geo.text import fold
from .http import FetchError, HttpClient
from .models import FieldStats, Job, RawPosting, SourceReport
from .skills import extract_skills
from .sources import BOARD_SOURCES, FEED_SOURCES, Fields, Source
from .text import clean_line, make_snippet, safe_url

log = logging.getLogger(__name__)

COMPANY_SUFFIX_RE = re.compile(
    r"[,.]?\s+(inc|inc\.|llc|ltd|ltd\.|limited|gmbh|ag|se|plc|corp|corp\.|corporation|co|bv|b\.v\.|sa|s\.a\.|srl|oy|ab|as|pvt|private|pte)\b\.?",
    re.IGNORECASE,
)
SENIORITY_HINTS = {
    "internship": "intern",
    "intern": "intern",
    "entry_level": "junior",
    "entry-level": "junior",
    "entry level": "junior",
    "junior": "junior",
    "associate": "junior",
    "mid_level": "mid",
    "mid-level": "mid",
    "mid level": "mid",
    "experienced": "mid",
    "senior": "senior",
    "senior_level": "senior",
    "lead": "lead",
    "director": "manager",
    "executive": "manager",
    "manager": "manager",
}
PARTIAL_FAILURE_RATIO = 0.2


@dataclass
class RunResult:
    started_at: datetime
    finished_at: datetime | None = None
    jobs: list[Job] = field(default_factory=list)
    reports: list[SourceReport] = field(default_factory=list)
    requests: int = 0

    @property
    def status(self) -> str:
        if not self.reports:
            return "failed"
        failed = sum(r.status == "failed" for r in self.reports)
        if failed == len(self.reports):
            return "failed"
        return "partial" if failed or any(r.status in ("partial", "skipped") for r in self.reports) else "ok"

    def totals(self) -> dict[str, int]:
        keys = ("fetched", "parsed", "kept", "dropped_invalid", "dropped_not_it", "dropped_location", "dropped_old", "dropped_blocked")
        totals = {k: sum(getattr(r, k) for r in self.reports) for k in keys}
        totals.update(
            sources=len(self.reports),
            sources_ok=sum(r.status == "ok" for r in self.reports),
            sources_failed=sum(r.status == "failed" for r in self.reports),
            jobs_unique=len(self.jobs),
            requests=self.requests,
        )
        return totals


def company_key(name: str) -> str:
    return fold(COMPANY_SUFFIX_RE.sub("", name)).strip(" .,")


def normalise(raw: RawPosting, source: Source, report: SourceReport, blocklist: Blocklist, max_age_days: int) -> Job | None:
    """Validate required fields, derive everything else, and apply the site's filters."""
    title = clean_line(raw.title, 200)
    company = clean_line(raw.company, 120)
    url = safe_url(raw.url)
    external_id = clean_line(raw.external_id, 200)
    if not (title and company and url and external_id):
        report.dropped_invalid += 1
        return None
    if blocklist.blocks(company, url):
        report.dropped_blocked += 1
        return None

    cls = classify(title, raw.department)
    if cls.category is None:
        report.dropped_not_it += 1
        return None

    loc = resolve_locations(raw.location_texts, raw.country_hints, raw.remote, raw.work_mode, mode_texts=[title])
    if not loc.is_relevant:
        report.dropped_location += 1
        return None

    now = datetime.now(UTC)
    if (raw.posted_at and raw.posted_at < now - timedelta(days=max_age_days)) or (raw.expires_at and raw.expires_at < now):
        report.dropped_old += 1
        return None

    seniority = cls.seniority
    if seniority is None and raw.seniority_hint:
        seniority = SENIORITY_HINTS.get(fold(str(raw.seniority_hint)).replace(" ", "_")) or SENIORITY_HINTS.get(
            fold(str(raw.seniority_hint))
        )

    description = raw.description or ""
    primary_place = loc.countries[0] if loc.countries else ("remote" if loc.work_mode == "remote" else "-")
    return Job(
        id=f"{source.key}:{external_id}"[:300],
        source=source.type,
        source_key=source.key,
        external_id=external_id,
        title=title,
        company=company,
        url=url,
        location=loc.display,
        countries=loc.countries[:20],
        match_countries=loc.match_countries,
        remote_unspecified=loc.remote_unspecified,
        remote_label=loc.remote_label,
        work_mode=loc.work_mode,
        posted_at=raw.posted_at,
        expires_at=raw.expires_at,
        snippet=make_snippet(description),
        employment_type=clean_line(raw.employment_type, 40),
        salary=clean_line(raw.salary, 80),
        category=cls.category,
        seniority=seniority,
        skills=extract_skills(title, description),
        dedupe_key=f"{company_key(company)}|{fold(title)}|{primary_place}"[:400],
        source_priority=source.priority,
    )


def run_source(source: Source, blocklist: Blocklist, max_age_days: int) -> tuple[SourceReport, list[Job]]:
    report = SourceReport(source=source.type, source_key=source.key, label=source.display_name)
    started = time.monotonic()
    jobs: list[Job] = []
    try:
        items = list(source.fetch())
    except FetchError as exc:
        report.status, report.error = "failed", str(exc)[:500]
        report.duration_ms = int((time.monotonic() - started) * 1000)
        return report, jobs
    except Exception as exc:
        log.exception("source %s crashed while fetching", source.key)
        report.status, report.error = "failed", f"{type(exc).__name__}: {exc}"[:500]
        report.duration_ms = int((time.monotonic() - started) * 1000)
        return report, jobs

    report.fetched = len(items)
    report.full_snapshot = source.full_snapshot
    parse_errors = 0
    for item in items:
        stats = FieldStats()
        try:
            raw = source.parse(item, Fields(stats))
        except Exception:  # noqa: BLE001 - a required field is missing or the item is malformed
            parse_errors += 1
            report.dropped_invalid += 1
            continue
        if raw is None:
            continue  # the source deliberately skipped it (e.g. expired)
        report.parsed += 1
        report.stats.merge(stats)
        try:
            job = normalise(raw, source, report, blocklist, max_age_days)
        except Exception:
            log.exception("normalising a %s job failed", source.key)
            report.dropped_invalid += 1
            continue
        if job:
            jobs.append(job)
    report.kept = len(jobs)
    if items and parse_errors / len(items) > PARTIAL_FAILURE_RATIO:
        report.status = "partial"
        report.error = f"{parse_errors} of {len(items)} items could not be read; the source format may have changed"
    report.duration_ms = int((time.monotonic() - started) * 1000)
    return report, jobs


def build_sources(http: HttpClient, companies: CompaniesFile, sources: SourcesFile, only: set[str] | None = None) -> list[Source]:
    built: list[Source] = []
    for name, feed in sources.feeds.items():
        if not feed.enabled:
            continue
        options = {k: v for k, v in (feed.model_extra or {}).items()}
        built.append(FEED_SOURCES[name](http, **options))
    for company in companies.companies:
        if not company.enabled:
            continue
        cls = BOARD_SOURCES[company.ats]
        options = {"region": company.region, "domain": company.domain, "pages": [str(p) for p in company.pages]}
        built.append(cls(http, company=company.name, board=company.board, **options))
    if only:
        built = [s for s in built if s.key in only or s.type in only]
    return built


def dedupe(jobs: list[Job]) -> list[Job]:
    """Keep one job per id, and for the same job listed by several sources prefer the direct one."""
    by_id: dict[str, Job] = {}
    for job in jobs:
        by_id.setdefault(job.id, job)
    best: dict[str, Job] = {}
    for job in by_id.values():
        current = best.get(job.dedupe_key)
        if current is None or job.source_priority > current.source_priority:
            best[job.dedupe_key] = job
    keep = {id(j) for j in best.values()}
    return [j for j in by_id.values() if id(j) in keep]


def run(
    http: HttpClient,
    companies: CompaniesFile,
    sources: SourcesFile,
    blocklist: Blocklist,
    only: set[str] | None = None,
) -> RunResult:
    settings = sources.settings
    result = RunResult(started_at=datetime.now(UTC))
    todo = build_sources(http, companies, sources, only)
    deadline = time.monotonic() + settings.run_deadline_minutes * 60
    log.info("running %d sources with %d workers", len(todo), settings.workers)

    all_jobs: list[Job] = []
    with ThreadPoolExecutor(max_workers=settings.workers, thread_name_prefix="source") as pool:
        pending: dict[Future, Source] = {}
        queue = list(todo)
        while queue or pending:
            while queue and len(pending) < settings.workers and time.monotonic() < deadline:
                source = queue.pop(0)
                pending[pool.submit(run_source, source, blocklist, settings.max_age_days)] = source
            if queue and time.monotonic() >= deadline:
                for source in queue:
                    result.reports.append(
                        SourceReport(
                            source=source.type,
                            source_key=source.key,
                            label=source.display_name,
                            status="skipped",
                            error="run time limit reached before this source started",
                        )
                    )
                queue.clear()
            if not pending:
                break
            done, _ = wait(pending, timeout=5, return_when=FIRST_COMPLETED)
            for future in done:
                source = pending.pop(future)
                report, jobs = future.result()
                result.reports.append(report)
                all_jobs.extend(jobs)
                level = logging.WARNING if report.status != "ok" else logging.INFO
                log.log(
                    level,
                    "%-40s %-8s fetched=%-5d kept=%-5d %s",
                    source.key,
                    report.status,
                    report.fetched,
                    report.kept,
                    report.error or "",
                )

    result.jobs = dedupe(all_jobs)
    result.requests = http.requests_made
    result.finished_at = datetime.now(UTC)
    return result
