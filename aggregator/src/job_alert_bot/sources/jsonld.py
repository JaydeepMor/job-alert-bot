"""Career pages that publish schema.org JobPosting data (the format search engines read).

Only pages listed in config/companies.yml are fetched, robots.txt is checked first,
and nothing behind a login is ever requested.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from typing import Any

from ..models import RawPosting
from ..text import html_to_text, parse_datetime
from .base import Fields, Source, country_code, employment_type, first, salary_text, text_or_none

LD_JSON_RE = re.compile(r"<script[^>]+type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL)
MAX_PAGES = 20


def _walk(node: Any) -> Iterator[dict]:
    if isinstance(node, list):
        for child in node:
            yield from _walk(child)
    elif isinstance(node, dict):
        kind = node.get("@type")
        kinds = kind if isinstance(kind, list) else [kind]
        if "JobPosting" in kinds:
            yield node
        for key in ("@graph", "itemListElement", "item", "mainEntity"):
            if key in node:
                yield from _walk(node[key])


def extract_job_postings(html: str) -> list[dict]:
    postings: list[dict] = []
    for block in LD_JSON_RE.findall(html):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        postings.extend(_walk(data))
    return postings


class JsonLd(Source):
    type = "jsonld"
    label = "Career page"
    priority = 90

    @property
    def key(self) -> str:
        return f"jsonld:{self.board}"

    def fetch(self) -> Iterable[Any]:
        pages: list[str] = list(self.options.get("pages") or [])[:MAX_PAGES]
        items: list[dict] = []
        for page in pages:
            html = self.http.get_text(page, check_robots=True, headers={"Accept": "text/html"})
            for posting in extract_job_postings(html):
                posting.setdefault("_page", page)
                items.append(posting)
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        valid_through = parse_datetime(item.get("validThrough"), allow_future=True)
        if valid_through and valid_through < datetime.now(UTC):
            return None  # expired posting

        def places() -> list[dict]:
            raw = item.get("jobLocation") or []
            return raw if isinstance(raw, list) else [raw]

        def locations() -> list[str]:
            texts = []
            for place in places():
                addr = (place or {}).get("address") or {}
                if isinstance(addr, str):
                    texts.append(addr)
                    continue
                country = addr.get("addressCountry")
                if isinstance(country, dict):
                    country = country.get("name")
                parts = [addr.get("addressLocality"), addr.get("addressRegion"), country]
                texts.append(", ".join(str(p) for p in parts if p))
            reqs = item.get("applicantLocationRequirements") or []
            for req in reqs if isinstance(reqs, list) else [reqs]:
                if isinstance(req, dict) and req.get("name"):
                    texts.append(str(req["name"]))
            return [t for t in texts if t]

        def countries() -> list[str]:
            codes = []
            for place in places():
                addr = (place or {}).get("address") or {}
                if isinstance(addr, dict):
                    codes.append(country_code(addr.get("addressCountry")))
            return [c for c in codes if c]

        def salary() -> str | None:
            base = item.get("baseSalary") or {}
            value = base.get("value") or {}
            if isinstance(value, dict):
                return salary_text(
                    value.get("minValue") or value.get("value"), value.get("maxValue"), base.get("currency"), value.get("unitText")
                )
            return salary_text(value, None, base.get("currency"))

        org = item.get("hiringOrganization") or {}
        identifier = item.get("identifier")
        if isinstance(identifier, dict):
            identifier = identifier.get("value")
        url = item.get("url") or item.get("_page")
        external_id = str(identifier or hashlib.sha256(f"{url}|{item.get('title')}".encode()).hexdigest()[:24])
        location_type = str(item.get("jobLocationType") or "").upper()
        return RawPosting(
            external_id=external_id,
            title=item["title"],
            company=self.company or (org.get("name") if isinstance(org, dict) else None) or "",
            url=url,
            location_texts=f.get("location", locations, []) or [],
            country_hints=f.get("country", countries, []) or [],
            remote=True if location_type == "TELECOMMUTE" else None,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("datePosted"))),
            expires_at=valid_through,
            description=f.get("description", lambda: html_to_text(item.get("description"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("employmentType"))),
            salary=f.get("salary", salary),
            department=f.get("department", lambda: text_or_none(first([item.get("occupationalCategory")]) or None, 80)),
        )
