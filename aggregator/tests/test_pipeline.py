from datetime import UTC, datetime, timedelta

import httpx

from job_alert_bot.config import Blocklist, CompaniesFile, SourcesFile
from job_alert_bot.models import RawPosting, SourceReport
from job_alert_bot.pipeline import dedupe, normalise, run, run_source
from job_alert_bot.sources import BOARD_SOURCES, FEED_SOURCES, Source


class Dummy(Source):
    type = "dummy"
    label = "Dummy"

    def fetch(self):
        return []

    def parse(self, item, f):
        return None


def make_raw(**overrides):
    values = {
        "external_id": "1",
        "title": "Backend Engineer",
        "company": "Acme GmbH",
        "url": "https://acme.example/jobs/1",
        "location_texts": ["Berlin, Germany"],
        "posted_at": datetime.now(UTC) - timedelta(days=2),
    }
    values.update(overrides)
    return RawPosting(**values)


def norm(raw, blocklist=None):
    report = SourceReport(source="dummy", source_key="dummy", label="Dummy")
    job = normalise(raw, Dummy(None), report, blocklist or Blocklist(), max_age_days=30)
    return job, report


def test_normalise_keeps_relevant_it_job():
    job, _ = norm(make_raw())
    assert job and job.countries == ["DE"] and job.category == "engineering"
    assert job.dedupe_key == "acme|backend engineer|DE"


def test_filters():
    assert norm(make_raw(title="Account Executive"))[1].dropped_not_it == 1
    assert norm(make_raw(location_texts=["Tokyo, Japan"]))[1].dropped_location == 1
    assert norm(make_raw(posted_at=datetime.now(UTC) - timedelta(days=45)))[1].dropped_old == 1
    assert norm(make_raw(expires_at=datetime.now(UTC) - timedelta(days=1)))[1].dropped_old == 1
    assert norm(make_raw(url="javascript:alert(1)"))[1].dropped_invalid == 1
    assert norm(make_raw(), Blocklist(companies=["acme gmbh"]))[1].dropped_blocked == 1


def test_dedupe_prefers_direct_source():
    low, _ = norm(make_raw())
    high, _ = norm(make_raw(external_id="2"))
    low.source_priority, high.source_priority = 40, 100
    assert dedupe([low, high]) == [high]


def test_run_survives_a_crashing_source(make_http):
    class Crashing(Dummy):
        type = "crashing"

        def fetch(self):
            raise RuntimeError("boom")

    report, jobs = run_source(Crashing(None), Blocklist(), 30)
    assert report.status == "failed" and "boom" in report.error and jobs == []


def test_partial_status_when_many_items_are_unreadable(make_http):
    payload = {"jobs": [{"id": i} for i in range(5)]}  # no titles or URLs at all
    http = make_http(lambda r: httpx.Response(200, json=payload))
    report, _ = run_source(BOARD_SOURCES["greenhouse"](http, company="Acme", board="acme"), Blocklist(), 30)
    assert report.status == "partial" and report.dropped_invalid == 5


def test_full_run_with_mocked_sources(make_http):
    def handler(request):
        if "greenhouse" in request.url.host:
            return httpx.Response(
                200, json={"jobs": [{"id": 1, "title": "SRE", "absolute_url": "https://x.example/1", "location": {"name": "Remote - US"}}]}
            )
        return httpx.Response(503)

    http = make_http(handler, retries=0)
    companies = CompaniesFile(
        companies=[{"name": "Acme", "ats": "greenhouse", "board": "acme"}, {"name": "Beta", "ats": "lever", "board": "beta"}]
    )
    sources = SourcesFile(feeds={"remoteok": {"enabled": True}, "arbeitnow": {"enabled": False}})
    result = run(http, companies, sources, Blocklist())
    statuses = {r.source_key: r.status for r in result.reports}
    assert statuses == {"greenhouse:acme": "ok", "lever:beta": "failed", "remoteok": "failed"}
    assert result.status == "partial"
    assert len(result.jobs) == 1 and result.jobs[0].match_countries == ["US"]
    assert "arbeitnow" not in statuses  # disabled feeds are not run
    assert set(FEED_SOURCES) == {"usajobs", "arbeitnow", "remoteok", "himalayas"}
