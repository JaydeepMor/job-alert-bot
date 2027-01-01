"""A polite HTTP client: honest User-Agent, timeouts, retries with back-off, per-host pacing."""

from __future__ import annotations

import logging
import random
import threading
import time
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import httpx

log = logging.getLogger(__name__)

PROJECT_URL = "https://github.com/JaydeepMor/job-alert-bot"
USER_AGENT = f"JobAlertBot/1.0 (+{PROJECT_URL})"
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_RETRY_AFTER_SECONDS = 60


class FetchError(Exception):
    """A request failed after all retries (or was not allowed)."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class RobotsDisallowed(FetchError):
    pass


class HttpClient:
    def __init__(
        self,
        timeout: float = 20.0,
        retries: int = 3,
        min_interval: float = 0.35,
        max_per_host: int = 3,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            timeout=httpx.Timeout(timeout, connect=10.0),
            headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/html;q=0.8, */*;q=0.5"},
            follow_redirects=True,
            transport=transport,
        )
        self.retries = retries
        self.min_interval = min_interval
        self.max_per_host = max_per_host
        self._lock = threading.Lock()
        self._host_sem: dict[str, threading.Semaphore] = {}
        self._host_next: dict[str, float] = {}
        self._robots: dict[str, RobotFileParser | None] = {}
        self.requests_made = 0

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> HttpClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- pacing -------------------------------------------------------------
    def _semaphore(self, host: str) -> threading.Semaphore:
        with self._lock:
            if host not in self._host_sem:
                self._host_sem[host] = threading.Semaphore(self.max_per_host)
            return self._host_sem[host]

    def _wait_turn(self, host: str) -> None:
        with self._lock:
            now = time.monotonic()
            start = max(now, self._host_next.get(host, 0.0))
            self._host_next[host] = start + self.min_interval
        delay = start - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    # -- robots.txt (only for HTML pages; JSON APIs are published for programmatic use) --
    def allowed_by_robots(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        with self._lock:
            cached = self._robots.get(origin, ...)
        if cached is ...:
            parser: RobotFileParser | None = RobotFileParser()
            try:
                response = self._client.get(origin + "/robots.txt", timeout=10.0)
                if response.status_code >= 400:
                    parser = None  # no robots.txt: everything allowed
                else:
                    parser.parse(response.text.splitlines())
            except httpx.HTTPError:
                parser = None
            with self._lock:
                self._robots[origin] = parser
            cached = parser
        return cached is None or cached.can_fetch(USER_AGENT, url)

    # -- requests -----------------------------------------------------------
    def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        json: Any = None,
        auth: tuple[str, str] | None = None,
        check_robots: bool = False,
    ) -> httpx.Response:
        host = urlsplit(url).netloc
        if check_robots and not self.allowed_by_robots(url):
            raise RobotsDisallowed(f"robots.txt disallows {url}")
        last_error: str = ""
        status: int | None = None
        for attempt in range(self.retries + 1):
            with self._semaphore(host):
                self._wait_turn(host)
                try:
                    self.requests_made += 1
                    response = self._client.request(method, url, params=params, headers=headers, json=json, auth=auth)
                except httpx.TimeoutException as exc:
                    last_error, status = f"timeout: {exc}", None
                    response = None
                except httpx.HTTPError as exc:
                    last_error, status = f"{type(exc).__name__}: {exc}", None
                    response = None
            if response is not None:
                status = response.status_code
                if status < 400:
                    return response
                if status not in RETRY_STATUSES:
                    raise FetchError(f"HTTP {status} for {_redact(url)}", status)
                last_error = f"HTTP {status}"
            if attempt < self.retries:
                time.sleep(self._backoff(attempt, response))
        raise FetchError(f"{last_error} for {_redact(url)} after {self.retries + 1} attempts", status)

    def get_json(self, url: str, **kwargs: Any) -> Any:
        response = self.request("GET", url, **kwargs)
        try:
            return response.json()
        except ValueError as exc:
            raise FetchError(f"invalid JSON from {_redact(url)}: {exc}", response.status_code) from exc

    def get_text(self, url: str, **kwargs: Any) -> str:
        return self.request("GET", url, **kwargs).text

    @staticmethod
    def _backoff(attempt: int, response: httpx.Response | None) -> float:
        if response is not None:
            retry_after = response.headers.get("Retry-After")
            if retry_after:
                seconds: float | None = None
                if retry_after.strip().isdigit():
                    seconds = float(retry_after)
                else:
                    try:
                        seconds = parsedate_to_datetime(retry_after).timestamp() - time.time()
                    except (TypeError, ValueError):
                        seconds = None
                if seconds is not None:
                    return max(0.5, min(seconds, MAX_RETRY_AFTER_SECONDS))
        return min(2.0**attempt + random.uniform(0, 0.5), 20.0)


def _redact(url: str) -> str:
    """Drop the query string from URLs in error messages so API keys never reach logs."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}{parts.path}"
