from datetime import UTC, datetime, timedelta

from job_alert_bot.text import clean_line, html_to_text, make_snippet, parse_datetime, safe_url


def test_html_to_text_handles_escaped_html_and_scripts():
    html = "&lt;p&gt;Hello &amp;amp; welcome&lt;/p&gt;&lt;script&gt;alert(1)&lt;/script&gt;&lt;ul&gt;&lt;li&gt;Python&lt;/li&gt;&lt;/ul&gt;"
    text = html_to_text(html)
    assert "alert" not in text
    assert "Hello & welcome" in text
    assert "Python" in text


def test_snippet_is_short_and_removes_contacts():
    text = "Contact jane.doe@example.com or +44 20 7946 0958 for details. " + "word " * 200
    snippet = make_snippet(text)
    assert snippet and len(snippet) <= 501
    assert "@" not in snippet
    assert "7946" not in snippet
    assert snippet.endswith("…")


def test_safe_url():
    assert safe_url("https://example.com/job/1") == "https://example.com/job/1"
    assert safe_url("http://example.com/x") == "https://example.com/x"
    assert safe_url("javascript:alert(1)") is None
    assert safe_url("/relative/path") is None
    assert safe_url('https://example.com/"onmouseover') is None
    assert safe_url("https://www.usajobs.gov:443/job/1") == "https://www.usajobs.gov/job/1"


def test_parse_datetime_formats():
    assert parse_datetime("2026-12-01") == datetime(2026, 12, 1, tzinfo=UTC)
    assert parse_datetime("2026-12-01T10:00:00Z").hour == 10
    assert parse_datetime("2026-06-03 08:12:38 UTC").minute == 12
    assert parse_datetime(1786469891368).year == 2026  # milliseconds
    assert parse_datetime("not a date") is None


def test_parse_datetime_rejects_future_unless_allowed():
    future = (datetime.now(UTC) + timedelta(days=10)).isoformat()
    assert parse_datetime(future) is None
    assert parse_datetime(future, allow_future=True) is not None


def test_clean_line():
    assert clean_line("  Senior\n  Engineer\x00 ", 100) == "Senior Engineer"
    assert clean_line("x" * 500, 10) == "x" * 10
    assert clean_line("", 10) is None


def test_double_escaped_html_and_mojibake():
    assert html_to_text("<p>&lt;p&gt;&lt;strong&gt;Join us&lt;/strong&gt;&lt;/p&gt;</p>") == "Join us"
    assert html_to_text("peopleâ\x80\x99s platform") == "people\u2019s platform"
    assert clean_line("Caf\u00c3\u00a9 Engineer", 50) == "Caf\u00e9 Engineer"
