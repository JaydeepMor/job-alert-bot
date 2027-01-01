"""Location parsing: free-text job locations to countries, work mode and remote scope."""

from .resolver import LocationResult, resolve_locations

__all__ = ["LocationResult", "resolve_locations"]
