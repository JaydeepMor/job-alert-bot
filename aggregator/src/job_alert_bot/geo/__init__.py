"""Location parsing: free-text job locations to countries, work mode and remote scope."""

from .regions import EU_COUNTRIES, TARGET_COUNTRIES, country_name
from .resolver import LocationResult, resolve_locations

__all__ = ["EU_COUNTRIES", "TARGET_COUNTRIES", "LocationResult", "country_name", "resolve_locations"]
