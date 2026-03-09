"""Base watch provider interface."""

from abc import ABC, abstractmethod
from datetime import date
from hara.models import Activity, HealthStats, SleepData


class WatchProvider(ABC):
    """Abstract interface for watch data providers."""

    @abstractmethod
    async def authenticate(self, username: str, password: str) -> bool:
        """Authenticate with the watch service."""
        pass

    @abstractmethod
    async def get_activities(self, start_date: date, end_date: date) -> list[Activity]:
        """Fetch activities in date range."""
        pass

    @abstractmethod
    async def get_health_stats(self, target_date: date) -> HealthStats | None:
        """Fetch health stats for a specific date."""
        pass

    @abstractmethod
    async def get_sleep_data(self, target_date: date) -> SleepData | None:
        """Fetch sleep data for a specific date."""
        pass
