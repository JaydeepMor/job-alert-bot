"""Applies supabase/migrations/*.sql in order, once each, inside a transaction per file."""

from __future__ import annotations

import logging
from pathlib import Path

import psycopg

from .config import REPO_ROOT

log = logging.getLogger(__name__)
MIGRATIONS_DIR = REPO_ROOT / "supabase" / "migrations"


def pending(conn: psycopg.Connection, directory: Path = MIGRATIONS_DIR) -> list[Path]:
    with conn.cursor() as cur:
        cur.execute("create schema if not exists app_private")
        cur.execute(
            "create table if not exists app_private.schema_migrations (version text primary key, applied_at timestamptz not null default now())"
        )
        cur.execute("select version from app_private.schema_migrations")
        done = {row[0] for row in cur.fetchall()}
    conn.commit()
    return [p for p in sorted(directory.glob("*.sql")) if p.stem not in done]


def apply(dsn: str, directory: Path = MIGRATIONS_DIR, dry_run: bool = False) -> list[str]:
    applied: list[str] = []
    with psycopg.connect(dsn, autocommit=False, connect_timeout=20, application_name="job-alert-bot-migrate") as conn:
        todo = pending(conn, directory)
        if not todo:
            log.info("database is up to date")
        for path in todo:
            log.info("%s %s", "would apply" if dry_run else "applying", path.name)
            if dry_run:
                applied.append(path.stem)
                continue
            try:
                with conn.cursor() as cur:
                    cur.execute(path.read_text(encoding="utf-8"))
                    cur.execute("insert into app_private.schema_migrations (version) values (%s)", (path.stem,))
                conn.commit()
            except Exception:
                conn.rollback()
                log.error("migration %s failed and was rolled back", path.name)
                raise
            applied.append(path.stem)
    return applied
