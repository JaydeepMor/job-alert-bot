"""Registry of source adapters."""

from .ats import ATS_SOURCES
from .base import Fields, Source
from .feeds import FEED_SOURCES
from .jsonld import JsonLd

BOARD_SOURCES = {**ATS_SOURCES, JsonLd.type: JsonLd}
"""Sources configured per company in config/companies.yml."""

__all__ = ["BOARD_SOURCES", "FEED_SOURCES", "Fields", "Source"]
