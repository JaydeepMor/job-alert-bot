import httpx
import pytest
from pydantic import ValidationError

from job_alert_bot.config import CompaniesFile, load_blocklist, load_companies, load_sources
from job_alert_bot.http import FetchError


def test_repository_config_is_valid():
    companies = load_companies()
    sources = load_sources()
    load_blocklist()
    assert len(companies.companies) > 50
    assert sources.feeds["adzuna"].enabled is False  # needs a commercial licence for sites behind a login


@pytest.mark.parametrize(
    "entry",
    [
        {"name": "X", "ats": "unknown", "board": "x"},
        {"name": "X", "ats": "greenhouse", "board": "../etc/passwd"},
        {"name": "X", "ats": "greenhouse", "board": "x", "pages": ["https://x.example"]},
        {"name": "X", "ats": "jsonld", "board": "x", "pages": ["http://insecure.example"]},
        {"name": "X", "ats": "greenhouse", "board": "x", "extra": "field"},
    ],
)
def test_invalid_company_entries_are_rejected(entry):
    with pytest.raises(ValidationError):
        CompaniesFile(companies=[entry])


def test_duplicate_boards_are_rejected():
    with pytest.raises(ValidationError):
        CompaniesFile(companies=[{"name": "A", "ats": "lever", "board": "a"}, {"name": "B", "ats": "lever", "board": "A"}])


def test_retries_honour_retry_after(make_http, monkeypatch):
    calls, sleeps = [], []
    monkeypatch.setattr("job_alert_bot.http.time.sleep", lambda s: sleeps.append(s))

    def handler(request):
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(429, headers={"Retry-After": "7"})
        return httpx.Response(200, json={"ok": True})

    http = make_http(handler, retries=3)
    assert http.get_json("https://api.example/jobs") == {"ok": True}
    assert len(calls) == 3 and sleeps.count(7.0) == 2


def test_client_errors_are_not_retried_and_keys_are_redacted(make_http):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(401)

    http = make_http(handler, retries=3)
    with pytest.raises(FetchError) as err:
        http.get_json("https://api.example/search", params={"app_key": "SECRET123"})
    assert len(calls) == 1
    assert "SECRET123" not in str(err.value)


def test_user_agent_identifies_the_project(make_http):
    seen = {}

    def handler(request):
        seen["ua"] = request.headers["user-agent"]
        return httpx.Response(200, json={})

    make_http(handler).get_json("https://api.example/x")
    assert seen["ua"].startswith("JobAlertBot/") and "github.com" in seen["ua"]
