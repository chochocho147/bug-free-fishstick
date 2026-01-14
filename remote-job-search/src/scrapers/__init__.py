"""Job board scrapers."""

from .base import BaseScraper
from .remoteok import RemoteOKScraper
from .weworkremotely import WeWorkRemotelyScraper
from .remotive import RemotiveScraper

__all__ = [
    "BaseScraper",
    "RemoteOKScraper",
    "WeWorkRemotelyScraper",
    "RemotiveScraper",
]
