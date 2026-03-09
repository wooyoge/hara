"""Sync service - synchronizes watch data."""

from datetime import date, timedelta
from hara.providers import WatchProvider
from hara.db.repositories import ActivityRepository, HealthStatsRepository, SleepDataRepository, ActivitySplitRepository


class SyncService:
    """Watch data synchronization service."""

    def __init__(
        self,
        provider: WatchProvider,
        activity_repo: ActivityRepository,
        health_repo: HealthStatsRepository,
        sleep_repo: SleepDataRepository,
        split_repo: ActivitySplitRepository
    ):
        self.provider = provider
        self.activity_repo = activity_repo
        self.health_repo = health_repo
        self.sleep_repo = sleep_repo
        self.split_repo = split_repo

    async def sync_all(self, athlete_id: int, days: int = 7) -> dict[str, int]:
        """Sync all data types from watch."""
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        # Sync activities
        activities = await self.provider.get_activities(start_date, end_date)
        activity_count = 0
        split_count = 0
        for activity in activities:
            activity.athlete_id = athlete_id
            saved_activity = self.activity_repo.upsert(activity)
            activity_count += 1

            # Sync splits for this activity
            if hasattr(self.provider, 'get_activity_splits'):
                splits = await self.provider.get_activity_splits(activity.external_id)
                if splits:
                    for split in splits:
                        split.activity_id = saved_activity.id
                    self.split_repo.create_batch(splits)
                    split_count += len(splits)

        # Sync health stats
        health_count = 0
        for day_offset in range(days + 1):
            target_date = start_date + timedelta(days=day_offset)
            health_stats = await self.provider.get_health_stats(target_date)
            if health_stats:
                health_stats.athlete_id = athlete_id
                self.health_repo.upsert(health_stats)
                health_count += 1

        # Sync sleep data
        sleep_count = 0
        for day_offset in range(days + 1):
            target_date = start_date + timedelta(days=day_offset)
            sleep_data = await self.provider.get_sleep_data(target_date)
            if sleep_data:
                sleep_data.athlete_id = athlete_id
                self.sleep_repo.upsert(sleep_data)
                sleep_count += 1

        return {
            "activities": activity_count,
            "splits": split_count,
            "health_stats": health_count,
            "sleep_data": sleep_count
        }
