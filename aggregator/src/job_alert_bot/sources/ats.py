"""Public job-board APIs of applicant tracking systems (ATS).

These APIs are published by the ATS vendors so companies' open jobs can be shown
outside their own careers page. One request returns a company's whole job list.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from urllib.parse import quote
from xml.etree.ElementTree import Element

from defusedxml import ElementTree as SafeET

from ..models import RawPosting
from ..text import html_to_text, parse_datetime
from .base import Fields, Source, country_code, employment_type, first, salary_text, text_or_none


def _slug(board: str | None) -> str:
    return quote(board or "", safe="")


class Greenhouse(Source):
    type = "greenhouse"
    label = "Greenhouse"

    def fetch(self) -> Iterable[Any]:
        data = self.http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{_slug(self.board)}/jobs", params={"content": "true"})
        return data.get("jobs") or []

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        locations = f.get("location", lambda: [item["location"]["name"]], []) or []
        offices = f.get("offices", lambda: [o["name"] for o in item.get("offices") or [] if o.get("name")], []) or []
        return RawPosting(
            external_id=str(item["id"]),
            title=item["title"],
            company=self.company or item.get("company_name") or "",
            url=item["absolute_url"],
            location_texts=[*locations, *[o for o in offices if o not in locations]][:6],
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("first_published"))),
            description=f.get("description", lambda: html_to_text(item.get("content"))),
            department=f.get("department", lambda: first(d["name"] for d in item.get("departments") or [])),
        )


class Lever(Source):
    type = "lever"
    label = "Lever"

    def fetch(self) -> Iterable[Any]:
        host = "api.eu.lever.co" if self.options.get("region") == "eu" else "api.lever.co"
        data = self.http.get_json(f"https://{host}/v0/postings/{_slug(self.board)}", params={"mode": "json"})
        return data if isinstance(data, list) else []

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        cats = item.get("categories") or {}

        def locations() -> list[str]:
            values = [cats.get("location"), *(cats.get("allLocations") or [])]
            return [v for i, v in enumerate(values) if v and v not in values[:i]]

        def description() -> str:
            parts = [item.get("descriptionPlain") or html_to_text(item.get("description"))]
            for block in item.get("lists") or []:
                parts.append(f"{block.get('text', '')}\n{html_to_text(block.get('content'))}")
            parts.append(item.get("additionalPlain") or "")
            return "\n".join(p for p in parts if p).strip()

        def salary() -> str | None:
            rng = item.get("salaryRange") or {}
            return salary_text(rng.get("min"), rng.get("max"), rng.get("currency"), rng.get("interval"))

        mode = (item.get("workplaceType") or "").lower()
        return RawPosting(
            external_id=str(item["id"]),
            title=item["text"],
            company=self.company or "",
            url=item["hostedUrl"],
            location_texts=f.get("location", locations, []) or [],
            country_hints=f.get("country", lambda: [c for c in [country_code(item.get("country"))] if c], []) or [],
            work_mode={"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite"}.get(mode),
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("createdAt"))),
            description=f.get("description", description),
            employment_type=f.get("employment_type", lambda: employment_type(cats.get("commitment"))),
            salary=f.get("salary", salary),
            department=f.get("department", lambda: cats.get("department") or cats.get("team")),
        )


class Ashby(Source):
    type = "ashby"
    label = "Ashby"

    def fetch(self) -> Iterable[Any]:
        data = self.http.get_json(
            f"https://api.ashbyhq.com/posting-api/job-board/{_slug(self.board)}", params={"includeCompensation": "true"}
        )
        return [j for j in data.get("jobs") or [] if j.get("isListed", True)]

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        def locations() -> list[str]:
            values = [item.get("location")]
            values += [s.get("location") for s in item.get("secondaryLocations") or []]
            return [v for i, v in enumerate(values) if v and v not in values[:i]]

        def countries() -> list[str]:
            addresses = [item.get("address")] + [s.get("address") for s in item.get("secondaryLocations") or []]
            codes = [country_code((a or {}).get("postalAddress", {}).get("addressCountry")) for a in addresses]
            return [c for i, c in enumerate(codes) if c and c not in codes[:i]]

        def salary() -> str | None:
            comp = item.get("compensation") or {}
            return text_or_none(comp.get("scrapeableCompensationSalarySummary") or comp.get("compensationTierSummary"), 80)

        mode = (item.get("workplaceType") or "").lower()
        return RawPosting(
            external_id=str(item["id"]),
            title=item["title"],
            company=self.company or "",
            url=item.get("jobUrl") or item["applyUrl"],
            location_texts=f.get("location", locations, []) or [],
            country_hints=f.get("country", countries, []) or [],
            remote=item.get("isRemote") if mode not in ("hybrid", "onsite") else None,
            work_mode={"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(mode),
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("publishedAt"))),
            description=f.get("description", lambda: item.get("descriptionPlain") or html_to_text(item.get("descriptionHtml"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("employmentType"))),
            salary=f.get("salary", salary),
            department=f.get("department", lambda: item.get("department") or item.get("team")),
        )


class SmartRecruiters(Source):
    type = "smartrecruiters"
    label = "SmartRecruiters"
    PAGE = 100
    MAX_PAGES = 20

    def fetch(self) -> Iterable[Any]:
        base = f"https://api.smartrecruiters.com/v1/companies/{_slug(self.board)}/postings"
        offset, items = 0, []
        for _ in range(self.MAX_PAGES):
            data = self.http.get_json(base, params={"limit": self.PAGE, "offset": offset})
            page = data.get("content") or []
            items.extend(page)
            offset += len(page)
            if not page or offset >= int(data.get("totalFound") or 0):
                return items
        self.full_snapshot = False
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        loc = item.get("location") or {}
        company_id = (item.get("company") or {}).get("identifier") or self.board

        def location() -> list[str]:
            text = loc.get("fullLocation") or ", ".join(
                p for p in (loc.get("city"), loc.get("region"), loc.get("country", "").upper()) if p
            )
            return [text] if text else []

        mode = None
        if loc.get("remote"):
            mode = "remote"
        elif loc.get("hybrid"):
            mode = "hybrid"
        return RawPosting(
            external_id=str(item["id"]),
            title=item["name"],
            company=self.company or (item.get("company") or {}).get("name") or "",
            url=f"https://jobs.smartrecruiters.com/{quote(str(company_id), safe='')}/{quote(str(item['id']), safe='')}",
            location_texts=f.get("location", location, []) or [],
            country_hints=f.get("country", lambda: [c for c in [country_code(loc.get("country"))] if c], []) or [],
            work_mode=mode,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("releasedDate"))),
            employment_type=f.get("employment_type", lambda: employment_type((item.get("typeOfEmployment") or {}).get("label"))),
            department=f.get(
                "department", lambda: (item.get("department") or {}).get("label") or (item.get("function") or {}).get("label")
            ),
            seniority_hint=f.get("seniority", lambda: (item.get("experienceLevel") or {}).get("id")),
        )


class Workable(Source):
    type = "workable"
    label = "Workable"

    def fetch(self) -> Iterable[Any]:
        data = self.http.get_json(f"https://apply.workable.com/api/v1/widget/accounts/{_slug(self.board)}", params={"details": "true"})
        return data.get("jobs") or []

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        def locations() -> list[str]:
            rows = [loc for loc in item.get("locations") or [] if not loc.get("hidden")]
            texts = [", ".join(p for p in (r.get("city"), r.get("region"), r.get("country")) if p) for r in rows]
            if not texts:
                texts = [", ".join(p for p in (item.get("city"), item.get("state"), item.get("country")) if p)]
            return [t for t in texts if t]

        def countries() -> list[str]:
            codes = [country_code(r.get("countryCode") or r.get("country")) for r in item.get("locations") or []]
            return [c for c in codes if c]

        return RawPosting(
            external_id=str(item.get("shortcode") or item["id"]),
            title=item["title"],
            company=self.company or "",
            url=item.get("url") or item.get("shortlink") or item["application_url"],
            location_texts=f.get("location", locations, []) or [],
            country_hints=f.get("country", countries, []) or [],
            remote=True if item.get("telecommuting") else None,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("published_on") or item.get("created_at"))),
            description=f.get("description", lambda: html_to_text(item.get("description"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("employment_type"))),
            department=f.get("department", lambda: item.get("department") or item.get("function")),
            seniority_hint=f.get("seniority", lambda: item.get("experience")),
        )


class Recruitee(Source):
    type = "recruitee"
    label = "Recruitee"

    def fetch(self) -> Iterable[Any]:
        data = self.http.get_json(f"https://{_slug(self.board)}.recruitee.com/api/offers/")
        return [o for o in data.get("offers") or [] if o.get("status", "published") == "published"]

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        def locations() -> list[str]:
            rows = item.get("locations") or []
            texts = [", ".join(p for p in (r.get("city"), r.get("state"), r.get("country")) if p) for r in rows]
            if not any(texts):
                texts = [item.get("location") or ", ".join(p for p in (item.get("city"), item.get("country")) if p)]
            return [t for t in texts if t]

        def countries() -> list[str]:
            codes = [country_code(r.get("country_code")) for r in item.get("locations") or []]
            codes.append(country_code(item.get("country_code")))
            return [c for i, c in enumerate(codes) if c and c not in codes[:i]]

        def salary() -> str | None:
            s = item.get("salary") or {}
            return salary_text(s.get("min"), s.get("max"), s.get("currency"), s.get("period"))

        mode = None
        if item.get("remote"):
            mode = "remote"
        elif item.get("hybrid"):
            mode = "hybrid"
        elif item.get("on_site"):
            mode = "onsite"
        return RawPosting(
            external_id=str(item["id"]),
            title=item["title"],
            company=self.company or item.get("company_name") or "",
            url=item.get("careers_url") or item["careers_apply_url"],
            location_texts=f.get("location", locations, []) or [],
            country_hints=f.get("country", countries, []) or [],
            work_mode=mode,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("published_at") or item.get("created_at"))),
            description=f.get("description", lambda: html_to_text(f"{item.get('description') or ''}\n{item.get('requirements') or ''}")),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("employment_type_code"))),
            salary=f.get("salary", salary),
            department=f.get("department", lambda: item.get("department")),
            seniority_hint=f.get("seniority", lambda: item.get("experience_code")),
        )


class Personio(Source):
    type = "personio"
    label = "Personio"

    def fetch(self) -> Iterable[Any]:
        domain = self.options.get("domain") or "de"
        url = f"https://{_slug(self.board)}.jobs.personio.{domain}/xml"
        text = self.http.get_text(url)  # default language: "language=en" is empty for German-only ads
        root = SafeET.fromstring(text.encode("utf-8"))  # defusedxml: no entity expansion attacks
        return list(root.iter("position"))

    def parse(self, item: Element, f: Fields) -> RawPosting | None:
        def tag(name: str) -> str | None:
            node = item.find(name)
            return node.text.strip() if node is not None and node.text else None

        def description() -> str:
            parts = []
            for block in item.iter("jobDescription"):
                name, value = block.findtext("name") or "", block.findtext("value") or ""
                parts.append(f"{name}\n{html_to_text(value)}")
            return "\n".join(parts).strip()

        domain = self.options.get("domain") or "de"
        job_id = tag("id")
        offices = [tag("office"), *[o.text for o in item.findall("additionalOffices/office") if o.text]]
        return RawPosting(
            external_id=str(job_id),
            title=tag("name") or "",
            company=self.company or tag("subcompany") or "",
            url=tag("applyUrl") or f"https://{_slug(self.board)}.jobs.personio.{domain}/job/{quote(str(job_id), safe='')}",
            location_texts=f.get("location", lambda: [o for o in offices if o], []) or [],
            posted_at=f.get("posted_at", lambda: parse_datetime(tag("createdAt"))),
            description=f.get("description", description),
            employment_type=f.get("employment_type", lambda: employment_type(tag("schedule") or tag("employmentType"))),
            department=f.get("department", lambda: tag("department") or tag("recruitingCategory")),
            seniority_hint=f.get("seniority", lambda: tag("seniority")),
        )


ATS_SOURCES: dict[str, type[Source]] = {cls.type: cls for cls in (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Personio)}
