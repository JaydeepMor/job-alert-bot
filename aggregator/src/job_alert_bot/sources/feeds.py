"""Job APIs and feeds whose terms allow showing their jobs on a site like this one.

See docs/sources.md for the terms each one sets (attribution, link-back, limits).
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar

from ..http import FetchError
from ..models import RawPosting
from ..text import html_to_text, parse_datetime
from .base import Fields, Source, country_code, employment_type, first, salary_text


class USAJobs(Source):
    """Official US federal government jobs (open data, OPM terms of service)."""

    type = "usajobs"
    label = "USAJOBS"
    priority = 90
    attribution_url = "https://www.usajobs.gov/"
    PAGE = 500

    def fetch(self) -> Iterable[Any]:
        key, email = os.environ.get("USAJOBS_API_KEY"), os.environ.get("CONTACT_EMAIL")
        if not key or not email:
            raise FetchError("USAJOBS_API_KEY or CONTACT_EMAIL is not set")
        headers = {"Host": "data.usajobs.gov", "User-Agent": email, "Authorization-Key": key}
        codes = ";".join(str(c) for c in self.options.get("category_codes") or [2210])
        items: list[dict] = []
        for page in range(1, int(self.options.get("max_pages", 10)) + 1):
            data = self.http.get_json(
                "https://data.usajobs.gov/api/search",
                params={"JobCategoryCode": codes, "DatePosted": self.options.get("days", 30), "ResultsPerPage": self.PAGE, "Page": page},
                headers=headers,
            )
            result = data.get("SearchResult") or {}
            batch = [row.get("MatchedObjectDescriptor") or {} for row in result.get("SearchResultItems") or []]
            items.extend(batch)
            if len(batch) < self.PAGE:
                return items
        self.full_snapshot = False
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        details = (item.get("UserArea") or {}).get("Details") or {}

        def locations() -> list[str]:
            return [loc["LocationName"] for loc in item.get("PositionLocation") or [] if loc.get("LocationName")][:6]

        def salary() -> str | None:
            pay = first(item.get("PositionRemuneration") or []) or {}
            return salary_text(
                pay.get("MinimumRange"), pay.get("MaximumRange"), "USD", pay.get("Description") or pay.get("RateIntervalCode")
            )

        remote = details.get("RemoteIndicator")
        return RawPosting(
            external_id=str(item.get("PositionID") or item["MatchedObjectId"]),
            title=item["PositionTitle"],
            company=item.get("OrganizationName") or item.get("DepartmentName") or "US Federal Government",
            url=item["PositionURI"],
            location_texts=f.get("location", locations, []) or [],
            country_hints=["US"],
            remote=True if remote is True or str(remote).lower() == "true" else None,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("PublicationStartDate"))),
            expires_at=f.get("expires_at", lambda: parse_datetime(item.get("ApplicationCloseDate"), allow_future=True)),
            description=f.get("description", lambda: html_to_text(details.get("JobSummary") or item.get("QualificationSummary"))),
            employment_type=f.get(
                "employment_type", lambda: employment_type(first(s.get("Name") for s in item.get("PositionSchedule") or []))
            ),
            salary=f.get("salary", salary),
            department=f.get("department", lambda: item.get("DepartmentName")),
        )


class Arbeitnow(Source):
    """Arbeitnow job board API (mostly Germany and Europe; free for non-commercial use)."""

    type = "arbeitnow"
    label = "Arbeitnow"
    priority = 50
    attribution_url = "https://www.arbeitnow.com/"

    def fetch(self) -> Iterable[Any]:
        items: list[dict] = []
        max_pages = int(self.options.get("max_pages", 5))
        for page in range(1, max_pages + 1):
            data = self.http.get_json("https://www.arbeitnow.com/api/job-board-api", params={"page": page})
            batch = data.get("data") or []
            items.extend(batch)
            if not batch or not (data.get("links") or {}).get("next"):
                return items
        self.full_snapshot = False
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        return RawPosting(
            external_id=str(item["slug"]),
            title=item["title"],
            company=item["company_name"],
            url=item["url"],
            location_texts=f.get("location", lambda: [item["location"]] if item.get("location") else [], []) or [],
            remote=bool(item.get("remote")) if item.get("remote") is not None else None,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("created_at"))),
            description=f.get("description", lambda: html_to_text(item.get("description"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("job_types"))),
        )


class RemoteOK(Source):
    """Remote OK API. Terms: link back to the job on Remote OK and name Remote OK as the source."""

    type = "remoteok"
    label = "Remote OK"
    priority = 40
    attribution_url = "https://remoteok.com/"

    def fetch(self) -> Iterable[Any]:
        data = self.http.get_json("https://remoteok.com/api")
        return [row for row in data if isinstance(row, dict) and row.get("id") and row.get("position")]

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        return RawPosting(
            external_id=str(item["id"]),
            title=item["position"],
            company=item["company"],
            url=item["url"],  # the Remote OK page, as their API terms require
            location_texts=f.get("location", lambda: [item["location"]] if item.get("location") else [], []) or [],
            remote=True,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("epoch") or item.get("date"))),
            description=f.get("description", lambda: html_to_text(item.get("description"))),
            salary=f.get("salary", lambda: salary_text(item.get("salary_min"), item.get("salary_max"), "USD", "year")),
        )


class Himalayas(Source):
    """Himalayas remote jobs API. Terms: link to the job on Himalayas using applicationLink unchanged."""

    type = "himalayas"
    label = "Himalayas"
    priority = 40
    attribution_url = "https://himalayas.app/"
    IT_PARENT_CATEGORIES: ClassVar[frozenset[str]] = frozenset(
        {"Developer", "Data Science", "IT", "Design", "Product", "DevOps", "Engineering", "Security", "QA"}
    )

    def fetch(self) -> Iterable[Any]:
        headers = {}
        if os.environ.get("HIMALAYAS_API_KEY"):
            headers["Authorization"] = f"Bearer {os.environ['HIMALAYAS_API_KEY']}"
        since = datetime.now(UTC) - timedelta(days=int(self.options.get("days", 2)))
        items: list[dict] = []
        cursor = None
        for _ in range(int(self.options.get("max_pages", 60))):
            params = {"limit": 20}
            if cursor:
                params["cursor"] = cursor
            data = self.http.get_json("https://himalayas.app/jobs/api", params=params, headers=headers)
            batch = data.get("jobs") or []
            for job in batch:
                published = parse_datetime(job.get("pubDate"))
                if published and published < since:
                    self.full_snapshot = False
                    return items
                if set(job.get("parentCategories") or []) & self.IT_PARENT_CATEGORIES or not job.get("parentCategories"):
                    items.append(job)
            cursor = data.get("nextCursor")
            if not batch or not cursor:
                break
        self.full_snapshot = False  # incremental feed: closures are detected via expiryDate instead
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        expiry = parse_datetime(item.get("expiryDate"), allow_future=True)
        if expiry and expiry < datetime.now(UTC):
            return None
        restrictions = item.get("locationRestrictions") or []
        return RawPosting(
            external_id=str(item.get("guid") or item["applicationLink"]),
            title=item["title"],
            company=item["companyName"],
            url=item["applicationLink"],
            location_texts=f.get("location", lambda: list(restrictions)[:10] if restrictions else ["Worldwide"], []) or [],
            country_hints=f.get("country", lambda: [c for c in (country_code(r) for r in restrictions) if c], []) or [],
            remote=True,
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("pubDate"))),
            expires_at=expiry,
            description=f.get("description", lambda: html_to_text(item.get("description") or item.get("excerpt"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("employmentType"))),
            salary=f.get(
                "salary", lambda: salary_text(item.get("minSalary"), item.get("maxSalary"), item.get("currency"), item.get("salaryPeriod"))
            ),
            seniority_hint=f.get("seniority", lambda: first(item.get("seniority") or [])),
        )


class Adzuna(Source):
    """Adzuna search API.

    Disabled by default: Adzuna's terms require a commercial licence when listings are
    shown behind a login, which this site does. Enable only with a licence from Adzuna.
    """

    type = "adzuna"
    label = "Adzuna"
    priority = 30
    attribution_url = "https://www.adzuna.com/"

    def fetch(self) -> Iterable[Any]:
        app_id, app_key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
        if not app_id or not app_key:
            raise FetchError("ADZUNA_APP_ID or ADZUNA_APP_KEY is not set")
        items: list[dict] = []
        for country in self.options.get("countries") or []:
            for page in range(1, int(self.options.get("max_pages", 2)) + 1):
                data = self.http.get_json(
                    f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}",
                    params={
                        "app_id": app_id,
                        "app_key": app_key,
                        "results_per_page": 50,
                        "category": "it-jobs",
                        "max_days_old": self.options.get("days", 2),
                        "sort_by": "date",
                    },
                )
                batch = data.get("results") or []
                for row in batch:
                    row["_country"] = country
                items.extend(batch)
                if len(batch) < 50:
                    break
        self.full_snapshot = False
        return items

    def parse(self, item: dict, f: Fields) -> RawPosting | None:
        loc = item.get("location") or {}
        return RawPosting(
            external_id=str(item["id"]),
            title=html_to_text(item["title"]),
            company=(item.get("company") or {}).get("display_name") or "",
            url=item["redirect_url"],
            location_texts=f.get("location", lambda: [loc["display_name"]] if loc.get("display_name") else [], []) or [],
            country_hints=[c for c in [country_code(str(item.get("_country", "")).upper())] if c],
            posted_at=f.get("posted_at", lambda: parse_datetime(item.get("created"))),
            description=f.get("description", lambda: html_to_text(item.get("description"))),
            employment_type=f.get("employment_type", lambda: employment_type(item.get("contract_time") or item.get("contract_type"))),
            salary=f.get("salary", lambda: salary_text(item.get("salary_min"), item.get("salary_max"))),
        )


FEED_SOURCES: dict[str, type[Source]] = {cls.type: cls for cls in (USAJobs, Arbeitnow, RemoteOK, Himalayas, Adzuna)}
