import pytest

from job_alert_bot.geo import resolve_locations


@pytest.mark.parametrize(
    ("text", "countries", "mode"),
    [
        ("Bangalore, IN", ["IN"], "unknown"),
        ("Bengaluru, Karnataka, India", ["IN"], "unknown"),
        ("Gurgaon", ["IN"], "unknown"),
        ("Berlin, DE", ["DE"], "unknown"),
        ("München", ["DE"], "unknown"),
        ("Washington, D.C.", ["US"], "unknown"),
        ("Fayetteville, NC", ["US"], "unknown"),
        ("Cambridge, MA", ["US"], "unknown"),
        ("Austin, TX (Hybrid)", ["US"], "hybrid"),
        ("Dubai, United Arab Emirates", ["AE"], "unknown"),
        ("Abu Dhabi", ["AE"], "unknown"),
        ("Auckland, New Zealand", ["NZ"], "unknown"),
        ("Moscow, Russia", ["RU"], "unknown"),
        ("Remote - US", ["US"], "remote"),
        ("Remote in the US", ["US"], "remote"),
        ("Home based - UK", ["GB"], "remote"),
        ("Hybrid - Munich", ["DE"], "hybrid"),
        ("Warsaw, Poland (Remote)", ["PL"], "remote"),
    ],
)
def test_countries_and_mode(text, countries, mode):
    result = resolve_locations([text])
    assert result.countries == countries
    assert result.work_mode == mode
    assert result.is_relevant


@pytest.mark.parametrize("text", ["Singapore", "Tokyo, Japan", "Toronto, ON", "Remote - Canada", "Zurich, Switzerland"])
def test_countries_outside_coverage_are_not_relevant(text):
    assert not resolve_locations([text]).is_relevant


def test_remote_region_expands_to_covered_countries():
    emea = resolve_locations(["Remote (EMEA)"])
    assert emea.work_mode == "remote"
    assert {"DE", "GB", "AE", "FR"} <= set(emea.match_countries)
    assert "US" not in emea.match_countries
    assert emea.remote_label == "Remote – EMEA"

    apac = resolve_locations(["Remote - APAC"])
    assert apac.match_countries == ["IN", "NZ"]


def test_specific_region_wins_over_anywhere():
    result = resolve_locations(["Anywhere in Europe"])
    assert result.remote_regions == ["europe"]
    assert "US" not in result.match_countries


def test_plain_remote_is_unspecified():
    result = resolve_locations(["Remote"])
    assert result.remote_unspecified
    assert result.match_countries == []
    assert result.is_relevant


def test_lowercase_short_words_are_not_countries():
    # "in" and "us" are English words; only capitalised codes count.
    result = resolve_locations(["work with us in a great team"])
    assert result.countries == []


def test_structured_hints_and_title_remote():
    result = resolve_locations([], country_hints=["in"], mode_texts=["Backend Engineer (Remote)"])
    assert result.countries == ["IN"]
    assert result.work_mode == "remote"


def test_us_state_named_like_a_country():
    assert resolve_locations(["Georgia, United States"]).countries == ["US"]
    assert resolve_locations(["Tbilisi, Georgia"]).countries == ["GE"]


def test_contract_words_are_not_places():
    # "PERM" (permanent) must not be read as the Russian city Perm.
    assert resolve_locations(["PERM - N/A; San Francisco (US-SFO-MKT555)"]).countries == ["US"]


def test_display_drops_empty_parts():
    assert resolve_locations(["bengaluru, , India"]).display == "bengaluru, India"


def test_multiple_locations():
    result = resolve_locations(["New York, NY; London, UK"])
    assert result.countries == ["US", "GB"]
