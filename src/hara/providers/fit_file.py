"""FIT file provider for local file uploads."""

from datetime import date
from pathlib import Path
from hara.providers.base import WatchProvider
from hara.models import Activity, HealthStats, SleepData
from hara.fit.reader import read_fit_file


class FitFileProvider(WatchProvider):
    """Provider for reading local FIT files."""

    def __init__(self, fit_dir: Path):
        self.fit_dir = fit_dir

    async def authenticate(self, username: str, password: str) -> bool:
        """No authentication needed for local files."""
        return True

    async def get_activities(self, start_date: date, end_date: date) -> list[Activity]:
        """Read activities from FIT files in directory."""
        activities = []
        for fit_file in self.fit_dir.glob("*.fit"):
            activity = read_fit_file(str(fit_file))
            if activity and start_date <= activity.date <= end_date:
                activities.append(activity)
        return activities

    async def get_health_stats(self, target_date: date) -> HealthStats | None:
        """Not supported for FIT files."""
        return None

    async def get_sleep_data(self, target_date: date) -> SleepData | None:
        """Not supported for FIT files."""
        return None
