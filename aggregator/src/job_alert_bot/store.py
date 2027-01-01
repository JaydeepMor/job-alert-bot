"""Writes a run's results to Postgres (Supabase) over a direct connection."""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Iterable
from datetime import datetime

import psycopg
from psycopg.types.json import Jsonb

from .models import Job, SourceReport

log = logging.getLogger(__name__)

JOB_COLUMNS = (
    "id",
    "source",
    "source_key",
    "external_id",
    "title",
    "company",
    "url",
    "location",
    "countries",
    "match_countries",
    "remote_unspecified",
    "remote_label",
    "work_mode",
    "posted_at",
    "expires_at",
    "snippet",
    "employment_type",
    "salary",
    "category",
    "seniority",
    "skills",
    "dedupe_key",
    "source_priority",
)
UPDATE_COLUMNS = [c for c in JOB_COLUMNS if c != "id"]


class Store:
    def __init__(self, dsn: str) -> None:
        self.conn = psycopg.connect(dsn, autocommit=False, connect_timeout=20, application_name="job-alert-bot-collector")

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, exc_type, *_: object) -> None:
        if exc_type:
            self.conn.rollback()
        self.close()

    def begin_run(self, started_at: datetime) -> uuid.UUID:
        run_id = uuid.uuid4()
        with self.conn.cursor() as cur:
            cur.execute(
                "insert into public.collector_runs (id, started_at, status) values (%s, %s, 'running')",
                (run_id, started_at),
            )
        self.conn.commit()
        return run_id

    def save_jobs(self, jobs: Iterable[Job], seen_at: datetime) -> int:
        """Upsert jobs. New jobs get first_seen_at = seen_at; existing ones keep theirs and reopen if closed."""
        rows = [tuple(getattr(job, c) for c in JOB_COLUMNS) for job in jobs]
        if not rows:
            return 0
        with self.conn.cursor() as cur:
            cur.execute("create temporary table incoming (like public.jobs including defaults) on commit drop")
            with cur.copy(f"copy incoming ({', '.join(JOB_COLUMNS)}) from stdin") as copy:
                for row in rows:
                    copy.write_row(row)
            assignments = ", ".join(f"{c} = excluded.{c}" for c in UPDATE_COLUMNS)
            cur.execute(
                f"""
                insert into public.jobs ({", ".join(JOB_COLUMNS)}, first_seen_at, last_seen_at, closed_at)
                select {", ".join(JOB_COLUMNS)}, %(seen)s, %(seen)s, null from incoming
                on conflict (id) do update set {assignments}, last_seen_at = excluded.last_seen_at, closed_at = null
                """,
                {"seen": seen_at},
            )
            count = cur.rowcount
        self.conn.commit()
        return count

    def close_missing(self, source_keys: list[str], run_started: datetime) -> int:
        """Jobs that a fully fetched source no longer lists are marked closed."""
        if not source_keys:
            return 0
        with self.conn.cursor() as cur:
            cur.execute(
                """
                update public.jobs set closed_at = now()
                 where source_key = any(%s) and closed_at is null and last_seen_at < %s
                """,
                (source_keys, run_started),
            )
            count = cur.rowcount
        self.conn.commit()
        return count

    def maintain(self, max_age_days: int) -> dict:
        with self.conn.cursor() as cur:
            cur.execute("select app_private.mark_duplicates()")
            duplicates = cur.fetchone()[0]
            cur.execute("select app_private.cleanup(%s)", (max_age_days,))
            cleanup = cur.fetchone()[0]
        self.conn.commit()
        return {"duplicates_changed": duplicates, **(cleanup or {})}

    def finish_run(self, run_id: uuid.UUID, finished_at: datetime, status: str, totals: dict, reports: list[SourceReport]) -> None:
        with self.conn.cursor() as cur:
            cur.executemany(
                """
                insert into public.source_runs
                  (run_id, source, source_key, label, status, fetched, kept, dropped, field_fill, field_errors, duration_ms, error)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    (
                        run_id,
                        r.source,
                        r.source_key,
                        r.label[:200],
                        r.status,
                        r.fetched,
                        r.kept,
                        Jsonb(
                            {
                                "invalid": r.dropped_invalid,
                                "not_it": r.dropped_not_it,
                                "location": r.dropped_location,
                                "old": r.dropped_old,
                                "blocked": r.dropped_blocked,
                            }
                        ),
                        Jsonb(r.field_fill()),
                        Jsonb(r.stats.failed),
                        r.duration_ms,
                        (r.error or None) and r.error[:500],
                    )
                    for r in reports
                ],
            )
            cur.execute(
                "update public.collector_runs set finished_at = %s, status = %s, totals = %s where id = %s",
                (finished_at, status, Jsonb(json.loads(json.dumps(totals, default=str))), run_id),
            )
        self.conn.commit()

    def fail_run(self, run_id: uuid.UUID, finished_at: datetime, error: str) -> None:
        self.conn.rollback()
        with self.conn.cursor() as cur:
            cur.execute(
                "update public.collector_runs set finished_at = %s, status = 'failed', totals = %s where id = %s",
                (finished_at, Jsonb({"error": error[:500]}), run_id),
            )
        self.conn.commit()
