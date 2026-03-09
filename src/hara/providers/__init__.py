"""Watch data providers."""

from .base import WatchProvider
from .garmin import GarminProvider

__all__ = ["WatchProvider", "GarminProvider"]
