"""Turns free-text locations ("Bangalore, IN", "Remote - EMEA", "Berlin / Hybrid") into structured data."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from .data_loader import geo_data
from .regions import (
    CITY_ALIASES,
    COUNTRY_ALIASES,
    REGION_ALIASES,
    REGION_COUNTRIES,
    REGION_LABELS,
    TARGET_COUNTRIES,
    US_STATE_CODES,
    country_name,
)
from .text import fold

REMOTE_RE = re.compile(
    r"\b(remote|remotely|anywhere|work from home|wfh|home[- ]based|home office|homeoffice|"
    r"distributed|telecommut\w*|virtual|fully remote|100% remote|remote[- ]first)\b"
)
HYBRID_RE = re.compile(r"\b(hybrid|flexible working|partly remote|partially remote)\b")
ONSITE_RE = re.compile(r"\b(on[- ]?site|in[- ]office|office[- ]based|on premises?)\b")

SEGMENT_SPLIT_RE = re.compile(r"\s*(?:;|\||\n|•|·|\s/\s|\bor\b)\s*", re.IGNORECASE)
TOKEN_SPLIT_RE = re.compile(r"\s*(?:,|\(|\)|\[|\]|\s[-–—]\s|:|\s[-–—]|[-–—]\s|/)\s*")
NOISE_RE = re.compile(
    r"\b(remote|remotely|hybrid|on[- ]?site|onsite|in[- ]office|office|based|only|flexible|"
    r"work from home|wfh|home|fully|first|100%|multiple locations|various locations|locations?|"
    r"hq|headquarters|time ?zones?|timezone|friendly|preferred|required|country|any|within|from|"
    r"the|in|of|and|or|working|work|opportunity|position|job|team|area|region|metro|greater|"
    r"perm|permanent|temp|temporary|contract|full[- ]time|part[- ]time|n/?a|tbd|tba|various|multiple)\b",
    re.IGNORECASE,
)
WORD_RE = re.compile(r"[\w.'’]+", re.UNICODE)


@dataclass
class LocationResult:
    display: str | None = None
    countries: list[str] = field(default_factory=list)
    work_mode: str = "unknown"
    remote_regions: list[str] = field(default_factory=list)
    match_countries: list[str] = field(default_factory=list)
    remote_unspecified: bool = False
    remote_label: str | None = None

    @property
    def is_relevant(self) -> bool:
        """True when the job belongs to at least one country the site covers."""
        return bool(self.match_countries) or self.remote_unspecified


@lru_cache(maxsize=1)
def _aliases() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    countries = dict(geo_data().country_by_name)
    countries.update({fold(k): v for k, v in COUNTRY_ALIASES.items()})
    regions = {fold(k): v for k, v in REGION_ALIASES.items()}
    cities = {fold(k): fold(v) for k, v in CITY_ALIASES.items()}
    return countries, regions, cities


def _detect_mode(folded: str) -> str | None:
    if HYBRID_RE.search(folded):
        return "hybrid"
    if REMOTE_RE.search(folded):
        return "remote"
    if ONSITE_RE.search(folded):
        return "onsite"
    return None


def _lookup_phrase(phrase: str, original: str) -> tuple[str, str] | None:
    """Return ("country", ISO2) / ("region", key) / None for one short phrase."""
    countries, regions, _ = _aliases()
    if not phrase:
        return None
    if len(phrase) <= 3 and phrase.replace(".", "").isalpha():
        # Very short words only count when written in capitals ("US", "UK", "EU"),
        # so the English word "in" or "us" in a sentence is never read as a country.
        if original.replace(".", "") != original.replace(".", "").upper():
            return None
    if phrase in regions:
        return ("region", regions[phrase])
    if phrase in countries:
        return ("country", countries[phrase])
    return None


def _scan_words(token: str) -> list[tuple[str, str]]:
    """Find country and region names inside a longer phrase such as 'Anywhere in Europe'."""
    words = WORD_RE.findall(token)
    found: list[tuple[str, str]] = []
    i = 0
    while i < len(words):
        for size in (4, 3, 2, 1):
            chunk = words[i : i + size]
            if len(chunk) < size:
                continue
            original = " ".join(chunk)
            hit = _lookup_phrase(fold(original), original)
            if hit:
                found.append(hit)
                i += size
                break
        else:
            i += 1
    return found


def _city_candidates(name: str) -> list[list]:
    _, _, city_aliases = _aliases()
    key = city_aliases.get(name, name)
    return geo_data().cities.get(key, [])


def _resolve_segment(segment: str) -> tuple[list[str], list[str]]:
    """Return (countries, regions) for one location such as 'Austin, TX' or 'Remote (EMEA)'."""
    countries: list[str] = []
    regions: list[str] = []
    codes: list[str] = []
    city_hits: list[list[list]] = []
    admin_hits: list[list[list[str]]] = []

    tokens = [t.strip(" .") for t in TOKEN_SPLIT_RE.split(segment) if t and t.strip(" .")]
    for token in tokens:
        folded = fold(token)
        hit = _lookup_phrase(folded, token)
        if hit:
            (countries if hit[0] == "country" else regions).append(hit[1])
            continue
        if re.fullmatch(r"[A-Z]{2}", token):
            codes.append(token)
            continue
        cleaned = fold(NOISE_RE.sub(" ", token)).strip(" .-")
        if not cleaned:
            continue
        hit = _lookup_phrase(cleaned, NOISE_RE.sub(" ", token).strip())
        if hit:
            (countries if hit[0] == "country" else regions).append(hit[1])
            continue
        candidates = _city_candidates(cleaned)
        if candidates:
            city_hits.append(candidates)
            continue
        admin = geo_data().admin1.get(cleaned)
        if admin:
            admin_hits.append(admin)
            continue
        for kind, value in _scan_words(token):
            (countries if kind == "country" else regions).append(value)

    if len(countries) > 1:
        # "Georgia, United States": a name that is both a country and a region of another
        # country found in the same location is read as the region.
        for token in tokens:
            hit = _lookup_phrase(fold(token), token)
            if hit and hit[0] == "country":
                regions_of = {cc for cc, _ in geo_data().admin1.get(fold(token), [])}
                if regions_of & (set(countries) - {hit[1]}):
                    countries = [c for c in countries if c != hit[1]]
    if countries:
        return countries, regions

    for candidates in city_hits:
        ccs = [c[0] for c in candidates]
        chosen = None
        for code in codes:
            if code in ccs:
                chosen = code
            elif code in US_STATE_CODES and "US" in ccs:
                chosen = "US"
            if chosen:
                break
        if not chosen:
            for admin in admin_hits:
                for cc, a1 in admin:
                    if any(c[0] == cc and c[2] == a1 for c in candidates):
                        chosen = cc
                        break
                if chosen:
                    break
        if not chosen:
            chosen = candidates[0][0]
        countries.append(chosen)

    if not countries and admin_hits:
        for admin in admin_hits:
            ccs = [cc for cc, _ in admin]
            target = [cc for cc in ccs if cc in TARGET_COUNTRIES]
            countries.append((target or ccs)[0])

    if not countries and codes:
        for code in codes:
            if code in geo_data().countries:
                countries.append(code)
            elif code in US_STATE_CODES:
                countries.append("US")
    return countries, regions


def _tidy(text: str) -> str:
    """Collapse whitespace and empty parts such as "Bengaluru, , India"."""
    text = re.sub(r"(\s*,)+", ",", " ".join(text.split()))
    return re.sub(r",(?=\S)", ", ", text).strip(" ,;")


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    return [x for x in items if not (x in seen or seen.add(x))]


def resolve_locations(
    texts: list[str] | tuple[str, ...],
    country_hints: list[str] | tuple[str, ...] = (),
    remote_hint: bool | None = None,
    work_mode_hint: str | None = None,
    mode_texts: list[str] | tuple[str, ...] = (),
) -> LocationResult:
    """Resolve one job's location texts.

    texts: free-text locations from the source (one job may list several).
    country_hints: ISO2 codes the source states explicitly (trusted first).
    remote_hint / work_mode_hint: structured flags from the source, if any.
    mode_texts: other text (e.g. the title) used only to detect remote/hybrid.
    """
    clean_texts = [t for t in _dedupe([_tidy(str(t)) for t in texts if t]) if t]
    countries: list[str] = [c.upper() for c in country_hints if c and len(c) == 2]
    regions: list[str] = []
    modes: list[str] = []

    for text in clean_texts:
        mode = _detect_mode(fold(text))
        if mode:
            modes.append(mode)
        for segment in SEGMENT_SPLIT_RE.split(text):
            if segment and segment.strip():
                seg_countries, seg_regions = _resolve_segment(segment.strip())
                countries.extend(seg_countries)
                regions.extend(seg_regions)

    for text in mode_texts:
        if text:
            mode = _detect_mode(fold(str(text)))
            if mode in ("remote", "hybrid"):
                modes.append(mode)

    if work_mode_hint in ("remote", "hybrid", "onsite"):
        work_mode = work_mode_hint
    elif "hybrid" in modes:
        work_mode = "hybrid"
    elif remote_hint is True or "remote" in modes:
        work_mode = "remote"
    elif "onsite" in modes or (remote_hint is False and countries):
        work_mode = "onsite"
    else:
        work_mode = "unknown"

    countries = _dedupe(countries)
    regions = _dedupe(regions)
    if len(regions) > 1 and "worldwide" in regions:
        regions.remove("worldwide")  # "Anywhere in Europe" means Europe, not the whole world
    if regions and work_mode in ("unknown", "onsite"):
        work_mode = "remote"  # a region on its own ("EMEA") only makes sense for remote roles

    match = [c for c in countries if c in TARGET_COUNTRIES]
    if work_mode == "remote":
        for region in regions:
            match.extend(REGION_COUNTRIES.get(region, ()))
    match = sorted(set(match))

    remote_unspecified = work_mode == "remote" and not countries and not regions
    remote_label = None
    if work_mode == "remote":
        if regions:
            remote_label = "Remote – " + ", ".join(REGION_LABELS.get(r, r) for r in regions)
        elif countries:
            remote_label = "Remote – " + ", ".join(country_name(c) for c in countries[:3])
        else:
            remote_label = "Remote"

    display = "; ".join(clean_texts)[:200] or None
    if not display and countries:
        display = ", ".join(country_name(c) for c in countries[:3])

    return LocationResult(
        display=display,
        countries=countries,
        work_mode=work_mode,
        remote_regions=regions,
        match_countries=match,
        remote_unspecified=remote_unspecified,
        remote_label=remote_label,
    )
