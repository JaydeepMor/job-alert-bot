"""Plain-text helpers: HTML to text, snippets, personal-data removal, dates, URLs."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime, timedelta
from html.parser import HTMLParser
from urllib.parse import urlsplit

SNIPPET_LENGTH = 500

_BLOCK_TAGS = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article"}
_SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "iframe", "head"}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<![\w/])\+?\d[\d ().-]{7,}\d(?![\w/])")
URL_RE = re.compile(r"https?://\S+")
WS_RE = re.compile(r"[ \t\r\f\v]+")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in _SKIP_TAGS:
            self._skip += 1
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._skip:
            self._skip -= 1
        elif tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


TAG_RE = re.compile(r"</?[a-zA-Z][^>]{0,200}>")
MOJIBAKE_RE = re.compile(r"[\u00c2-\u00f4][\u0080-\u00bf]")


def fix_mojibake(text: str) -> str:
    """Repair UTF-8 text that was decoded as Latin-1 (e.g. "peopleâ\x80\x99s" -> "people's")."""
    if not MOJIBAKE_RE.search(text):
        return text
    for codec in ("latin-1", "cp1252"):
        try:
            return text.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return text


def _strip_tags(text: str) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(text)
        parser.close()
        return "".join(parser.parts)
    except Exception:  # noqa: BLE001 - malformed markup: fall back to a crude strip
        return TAG_RE.sub(" ", text)


def html_to_text(value: str | None) -> str:
    """Convert HTML to clean plain text. Handles entity-escaped HTML (Greenhouse) and double escaping."""
    if not value:
        return ""
    text = fix_mojibake(str(value))
    for _ in range(3):  # some feeds escape their HTML once or twice
        if "&lt;" in text and not TAG_RE.search(text):
            text = html.unescape(text)
        if not TAG_RE.search(text):
            break
        text = _strip_tags(text)
    text = html.unescape(text)
    if TAG_RE.search(text):
        text = TAG_RE.sub(" ", text)
    text = CONTROL_RE.sub(" ", text)
    lines = [WS_RE.sub(" ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def strip_personal_data(text: str) -> str:
    """Remove e-mail addresses and phone numbers (e.g. recruiter contacts) from job text."""
    text = EMAIL_RE.sub("[email removed]", text)
    return PHONE_RE.sub("[phone removed]", text)


def make_snippet(text: str, limit: int = SNIPPET_LENGTH) -> str | None:
    """A short plain-text extract; the full posting stays on the employer's site."""
    if not text:
        return None
    flat = " ".join(strip_personal_data(URL_RE.sub("", text)).split())
    if len(flat) <= limit:
        return flat or None
    cut = flat[:limit]
    space = cut.rfind(" ")
    if space > limit * 0.6:
        cut = cut[:space]
    return cut.rstrip(" ,.;:-") + "…"


def clean_line(value: object, limit: int) -> str | None:
    """Single-line text field: collapse whitespace, drop control characters, cap length."""
    if value is None:
        return None
    text = fix_mojibake(html.unescape(str(value)))
    text = CONTROL_RE.sub(" ", text)
    text = " ".join(text.split())
    if not text:
        return None
    return text[:limit].strip()


def safe_url(value: object) -> str | None:
    """Only absolute http(s) URLs with a host are accepted; http is upgraded to https."""
    if not value:
        return None
    url = str(value).strip()
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.netloc or any(c in url for c in " \n\r\t<>\"'"):
        return None
    if parts.scheme == "http":
        url = "https://" + url[len("http://") :]
    if parts.port in (80, 443):
        url = url.replace(f"{parts.hostname}:{parts.port}", parts.hostname or "", 1)
    return url[:2000]


def parse_datetime(value: object, allow_future: bool = False) -> datetime | None:
    """Parse ISO strings, 'YYYY-MM-DD', and unix seconds/milliseconds into aware UTC datetimes.

    Dates in the future (more than a day ahead) or before 2000 are rejected as bogus.
    """
    if value is None or value == "":
        return None
    dt: datetime | None = None
    try:
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().isdigit()):
            number = float(value)
            if number > 1e12:
                number /= 1000.0
            dt = datetime.fromtimestamp(number, tz=UTC)
        elif isinstance(value, datetime):
            dt = value
        else:
            text = str(value).strip().replace("Z", "+00:00").replace(" UTC", "+00:00")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
                text += "T00:00:00+00:00"
            dt = datetime.fromisoformat(text)
    except (ValueError, OverflowError, OSError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    dt = dt.astimezone(UTC)
    now = datetime.now(UTC)
    if (not allow_future and dt > now + timedelta(days=1)) or dt.year < 2000 or dt.year > 2100:
        return None
    return dt
