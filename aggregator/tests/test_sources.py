"""Source adapters parse the documented API shapes, and one broken field never loses a job."""

import json
import xml.sax.saxutils as su

import httpx

from job_alert_bot.config import Blocklist
from job_alert_bot.pipeline import run_source
from job_alert_bot.sources import BOARD_SOURCES, FEED_SOURCES

RECENT = "2026-12-28T10:00:00Z"


def json_handler(payload, status=200):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=payload)

    return handler


def run_board(make_http, ats, payload, **options):
    http = make_http(json_handler(payload))
    source = BOARD_SOURCES[ats](http, company="Acme", board="acme", **options)
    return run_source(source, Blocklist(), max_age_days=3650)


def test_greenhouse(make_http):
    payload = {
        "jobs": [
            {
                "id": 1,
                "title": "Senior Backend Engineer",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/1",
                "location": {"name": "Bengaluru, India"},
                "offices": [{"name": "Bengaluru"}],
                "first_published": RECENT,
                "content": "&lt;p&gt;Python and PostgreSQL. Email jobs@acme.com&lt;/p&gt;",
                "departments": [{"name": "Engineering"}],
            }
        ]
    }
    report, jobs = run_board(make_http, "greenhouse", payload)
    assert report.status == "ok" and report.kept == 1
    job = jobs[0]
    assert job.id == "greenhouse:acme:1"
    assert job.countries == ["IN"] and job.category == "engineering" and job.seniority == "senior"
    assert "Python" in job.skills and "@" not in (job.snippet or "")
    assert job.posted_at is not None


def test_one_broken_field_keeps_the_job(make_http):
    payload = {
        "jobs": [
            {
                "id": 2,
                "title": "DevOps Engineer",
                "absolute_url": "https://boards.greenhouse.io/acme/jobs/2",
                "location": "not-a-dict",  # broken: location should be an object
                "offices": [{"name": "Berlin, Germany"}],
                "first_published": RECENT,
                "content": None,
                "departments": "broken",
            }
        ]
    }
    report, jobs = run_board(make_http, "greenhouse", payload)
    assert report.kept == 1
    assert jobs[0].countries == ["DE"]
    assert report.stats.failed.get("location") == 1
    assert report.stats.failed.get("department") == 1


def test_missing_required_field_drops_only_that_job(make_http):
    payload = {
        "jobs": [
            {"id": 3, "absolute_url": "https://x.example/3", "location": {"name": "London, UK"}},  # no title
            {"id": 4, "title": "Data Engineer", "absolute_url": "https://x.example/4", "location": {"name": "London, UK"}},
        ]
    }
    report, jobs = run_board(make_http, "greenhouse", payload)
    assert report.dropped_invalid == 1
    assert [j.external_id for j in jobs] == ["4"]


def test_lever(make_http):
    payload = [
        {
            "id": "abc",
            "text": "Frontend Engineer",
            "hostedUrl": "https://jobs.lever.co/acme/abc",
            "createdAt": 1798000000000,
            "categories": {"location": "Auckland", "commitment": "Full-time", "team": "Web"},
            "country": "NZ",
            "workplaceType": "hybrid",
            "descriptionPlain": "React and TypeScript",
            "lists": [{"text": "You have", "content": "<li>CSS</li>"}],
            "salaryRange": {"min": 100000, "max": 130000, "currency": "NZD", "interval": "per-year-salary"},
        }
    ]
    _report, jobs = run_board(make_http, "lever", payload)
    job = jobs[0]
    assert job.countries == ["NZ"] and job.work_mode == "hybrid"
    assert job.employment_type == "Full-time"
    assert job.salary and job.salary.startswith("NZD 100,000–130,000")
    assert {"React", "TypeScript", "CSS"} <= set(job.skills)


def test_ashby_country_from_address(make_http):
    payload = {
        "jobs": [
            {
                "id": "x1",
                "title": "Machine Learning Engineer",
                "jobUrl": "https://jobs.ashbyhq.com/acme/x1",
                "isListed": True,
                "location": "Dubai",
                "address": {"postalAddress": {"addressCountry": "United Arab Emirates"}},
                "workplaceType": "OnSite",
                "publishedAt": RECENT,
                "descriptionPlain": "PyTorch",
                "compensation": {"scrapeableCompensationSalarySummary": "AED 30K - 40K"},
            },
            {"id": "hidden", "title": "Hidden", "jobUrl": "https://x.example", "isListed": False},
        ]
    }
    report, jobs = run_board(make_http, "ashby", payload)
    assert report.fetched == 1
    assert jobs[0].countries == ["AE"] and jobs[0].work_mode == "onsite" and jobs[0].salary == "AED 30K - 40K"


def test_smartrecruiters_paginates(make_http):
    pages = {
        0: {
            "totalFound": 2,
            "content": [
                {
                    "id": "1",
                    "name": "QA Engineer",
                    "releasedDate": RECENT,
                    "location": {"city": "Pune", "country": "in"},
                    "company": {"identifier": "Acme"},
                    "experienceLevel": {"id": "entry_level"},
                }
            ],
        },
        1: {
            "totalFound": 2,
            "content": [
                {
                    "id": "2",
                    "name": "Software Developer",
                    "releasedDate": RECENT,
                    "location": {"city": "Warsaw", "country": "pl", "remote": True},
                    "company": {"identifier": "Acme"},
                }
            ],
        },
    }

    def handler(request):
        return httpx.Response(200, json=pages[int(request.url.params["offset"])])

    http = make_http(handler)
    report, jobs = run_source(BOARD_SOURCES["smartrecruiters"](http, company="Acme", board="Acme"), Blocklist(), 3650)
    assert report.fetched == 2
    by_id = {j.external_id: j for j in jobs}
    assert by_id["1"].seniority == "junior" and by_id["1"].countries == ["IN"]
    assert by_id["2"].work_mode == "remote" and by_id["2"].url == "https://jobs.smartrecruiters.com/Acme/2"


def test_personio_xml(make_http):
    desc = su.escape("<p>Kubernetes and Go</p>")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?><workzag-jobs><position><id>77</id><office>Berlin</office>
      <name>Platform Engineer (m/w/d)</name><createdAt>{RECENT}</createdAt><schedule>full-time</schedule>
      <jobDescriptions><jobDescription><name>Tasks</name><value>{desc}</value></jobDescription></jobDescriptions>
      </position></workzag-jobs>"""

    http = make_http(lambda r: httpx.Response(200, text=xml))
    report, jobs = run_source(BOARD_SOURCES["personio"](http, company="Acme", board="acme"), Blocklist(), 3650)
    assert report.kept == 1
    assert jobs[0].url == "https://acme.jobs.personio.de/job/77"
    assert jobs[0].countries == ["DE"] and "Kubernetes" in jobs[0].skills


def test_jsonld_page_respects_robots_and_parses(make_http):
    posting = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": "Security Engineer",
        "datePosted": "2026-12-20",
        "url": "https://careers.example.com/jobs/9",
        "identifier": {"value": "9"},
        "hiringOrganization": {"name": "Example"},
        "jobLocationType": "TELECOMMUTE",
        "applicantLocationRequirements": {"@type": "Country", "name": "India"},
    }
    page = f'<html><script type="application/ld+json">{json.dumps({"@graph": [posting]})}</script></html>'

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(200, text=page)

    http = make_http(handler)
    source = BOARD_SOURCES["jsonld"](http, company="Example", board="example", pages=["https://careers.example.com/jobs"])
    report, jobs = run_source(source, Blocklist(), 3650)
    assert report.kept == 1 and jobs[0].work_mode == "remote" and jobs[0].countries == ["IN"]


def test_jsonld_blocked_by_robots(make_http):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        raise AssertionError("page must not be fetched")

    http = make_http(handler)
    source = BOARD_SOURCES["jsonld"](http, company="Example", board="example", pages=["https://careers.example.com/jobs"])
    report, _ = run_source(source, Blocklist(), 3650)
    assert report.status == "failed" and "robots" in report.error


def test_remoteok_skips_legal_notice_and_links_back(make_http):
    payload = [
        {"legal": "API Terms of Service"},
        {
            "id": "55",
            "position": "Senior Python Developer",
            "company": "Acme",
            "url": "https://remoteok.com/remote-jobs/55",
            "location": "Worldwide",
            "epoch": 1798000000,
            "description": "<p>Python</p>",
        },
    ]
    http = make_http(json_handler(payload))
    report, jobs = run_source(FEED_SOURCES["remoteok"](http), Blocklist(), 3650)
    assert report.fetched == 1
    assert jobs[0].url.startswith("https://remoteok.com/") and jobs[0].work_mode == "remote"


def test_usajobs_requires_key(make_http, monkeypatch):
    monkeypatch.delenv("USAJOBS_API_KEY", raising=False)
    http = make_http(json_handler({}))
    report, _ = run_source(FEED_SOURCES["usajobs"](http), Blocklist(), 3650)
    assert report.status == "failed" and "USAJOBS_API_KEY" in report.error


def test_http_error_marks_source_failed(make_http):
    http = make_http(json_handler({"error": "not found"}, status=404))
    report, jobs = run_source(BOARD_SOURCES["greenhouse"](http, company="Acme", board="acme"), Blocklist(), 3650)
    assert report.status == "failed" and "HTTP 404" in report.error and jobs == []
