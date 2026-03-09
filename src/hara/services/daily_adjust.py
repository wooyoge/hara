"""Daily adjustment service."""

from datetime import date
from hara.ai import AIEngine
from hara.db.repositories import DailyWorkoutRepository


class DailyAdjustService:
    """Daily workout adjustment service."""

    def __init__(self, workout_repo: DailyWorkoutRepository):
        self.workout_repo = workout_repo
        self.ai_engine = AIEngine()

    async def adjust_today(self, plan_id: int) -> dict:
        """Adjust today's workout based on current condition."""
        # TODO: Fetch today's workout and health data
        context = {
            "planned_workout": {},
            "health": {},
            "sleep": {},
            "training_load": 0,
            "athlete": {},
        }

        result = await self.ai_engine.adjust_daily_workout(context)
        return result
