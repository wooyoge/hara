"""CRUD repositories."""

from __future__ import annotations
import json
from datetime import date
from sqlalchemy.orm import Session
from hara.db.models import AthleteORM, GoalORM, TrainingPlanORM, DailyWorkoutORM, ActivityORM, HealthStatsORM, SleepDataORM, ActivitySplitORM
from hara.models import Athlete, Goal, TrainingPlan, DailyWorkout, Activity, HealthStats, SleepData, ActivitySplit


class AthleteRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, athlete: Athlete) -> Athlete:
        db_obj = AthleteORM(**athlete.model_dump(exclude={"id", "created_at"}))
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return Athlete.model_validate(db_obj, from_attributes=True)

    def get(self, athlete_id: int) -> Athlete | None:
        db_obj = self.db.query(AthleteORM).filter(AthleteORM.id == athlete_id).first()
        return Athlete.model_validate(db_obj, from_attributes=True) if db_obj else None

    def list(self) -> list[Athlete]:
        db_objs = self.db.query(AthleteORM).all()
        return [Athlete.model_validate(obj, from_attributes=True) for obj in db_objs]


class GoalRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, goal: Goal) -> Goal:
        data = goal.model_dump(exclude={"id", "created_at"})
        data["race_type"] = goal.race_type.value  # Convert enum to string value
        db_obj = GoalORM(**data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return Goal.model_validate(db_obj, from_attributes=True)

    def get(self, goal_id: int) -> Goal | None:
        db_obj = self.db.query(GoalORM).filter(GoalORM.id == goal_id).first()
        return Goal.model_validate(db_obj, from_attributes=True) if db_obj else None

    def list(self) -> list[Goal]:
        db_objs = self.db.query(GoalORM).all()
        return [Goal.model_validate(obj, from_attributes=True) for obj in db_objs]

    def get_active(self, athlete_id: int) -> Goal | None:
        """Get active goal (most recent, not past race date)."""
        from datetime import date
        db_obj = self.db.query(GoalORM).filter(
            GoalORM.athlete_id == athlete_id,
            GoalORM.race_date >= date.today()
        ).order_by(GoalORM.race_date).first()
        return Goal.model_validate(db_obj, from_attributes=True) if db_obj else None


class TrainingPlanRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, plan: TrainingPlan) -> TrainingPlan:
        data = plan.model_dump(exclude={"id", "created_at", "pace_zones"})
        data["pace_zones_json"] = plan.pace_zones.model_dump_json()
        db_obj = TrainingPlanORM(**data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return self._to_model(db_obj)

    def get(self, plan_id: int) -> TrainingPlan | None:
        db_obj = self.db.query(TrainingPlanORM).filter(TrainingPlanORM.id == plan_id).first()
        return self._to_model(db_obj) if db_obj else None

    def _to_model(self, db_obj: TrainingPlanORM) -> TrainingPlan:
        data = {k: v for k, v in db_obj.__dict__.items() if not k.startswith("_")}
        data["pace_zones"] = json.loads(data.pop("pace_zones_json"))
        return TrainingPlan.model_validate(data)

    def delete_by_goal(self, goal_id: int) -> None:
        self.db.query(TrainingPlanORM).filter(TrainingPlanORM.goal_id == goal_id).delete()
        self.db.commit()


class DailyWorkoutRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, workout: DailyWorkout) -> DailyWorkout:
        data = workout.model_dump(exclude={"id", "steps"}, mode="json")
        data["steps_json"] = json.dumps([s.model_dump(mode="json") for s in workout.steps])
        db_obj = DailyWorkoutORM(**data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return self._to_model(db_obj)

    def _to_model(self, db_obj: DailyWorkoutORM) -> DailyWorkout:
        data = {k: v for k, v in db_obj.__dict__.items() if not k.startswith("_")}
        data["steps"] = json.loads(data.pop("steps_json"))
        return DailyWorkout.model_validate(data)

    def list(self) -> list[DailyWorkout]:
        db_objs = self.db.query(DailyWorkoutORM).order_by(DailyWorkoutORM.date).all()
        return [self._to_model(obj) for obj in db_objs]

    def get_by_date(self, workout_date: date) -> list[DailyWorkout]:
        db_objs = self.db.query(DailyWorkoutORM).filter(DailyWorkoutORM.date == workout_date).all()
        return [self._to_model(obj) for obj in db_objs]

    def get_by_athlete_date(self, athlete_id: int, workout_date: date) -> DailyWorkout | None:
        db_obj = self.db.query(DailyWorkoutORM).filter(
            DailyWorkoutORM.athlete_id == athlete_id,
            DailyWorkoutORM.date == workout_date
        ).first()
        return self._to_model(db_obj) if db_obj else None

    def get_range(self, athlete_id: int, start: date, end: date) -> list[DailyWorkout]:
        db_objs = self.db.query(DailyWorkoutORM).filter(
            DailyWorkoutORM.athlete_id == athlete_id,
            DailyWorkoutORM.date >= start,
            DailyWorkoutORM.date <= end
        ).order_by(DailyWorkoutORM.date).all()
        return [self._to_model(obj) for obj in db_objs]

    def delete_by_plan(self, plan_id: int) -> None:
        self.db.query(DailyWorkoutORM).filter(DailyWorkoutORM.plan_id == plan_id).delete()
        self.db.commit()


class ActivityRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, activity: Activity) -> Activity:
        data = activity.model_dump(exclude={"id", "hr_zone_distribution"}, mode="json")
        if activity.hr_zone_distribution:
            data["hr_zone_distribution_json"] = json.dumps(activity.hr_zone_distribution)
        db_obj = ActivityORM(**data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return self._to_model(db_obj)

    def _to_model(self, db_obj: ActivityORM) -> Activity:
        data = {k: v for k, v in db_obj.__dict__.items() if not k.startswith("_")}
        if data.get("hr_zone_distribution_json"):
            data["hr_zone_distribution"] = json.loads(data.pop("hr_zone_distribution_json"))
        else:
            data.pop("hr_zone_distribution_json", None)
            data["hr_zone_distribution"] = None
        return Activity.model_validate(data)

    def upsert(self, activity: Activity) -> Activity:
        """Insert or update activity by external_id."""
        existing = self.db.query(ActivityORM).filter(
            ActivityORM.external_id == activity.external_id
        ).first()

        if existing:
            data = activity.model_dump(exclude={"id", "hr_zone_distribution"}, mode="json")
            if activity.hr_zone_distribution:
                data["hr_zone_distribution_json"] = json.dumps(activity.hr_zone_distribution)
            for key, value in data.items():
                setattr(existing, key, value)
            self.db.commit()
            self.db.refresh(existing)
            return self._to_model(existing)
        else:
            return self.create(activity)

    def get_by_date(self, athlete_id: int, activity_date: date) -> Activity | None:
        """Get activity for a specific date."""
        db_obj = self.db.query(ActivityORM).filter(
            ActivityORM.athlete_id == athlete_id,
            ActivityORM.date == activity_date
        ).first()
        return self._to_model(db_obj) if db_obj else None

    def get_range(self, athlete_id: int, start: date, end: date) -> list[Activity]:
        """Get activities within date range."""
        db_objs = self.db.query(ActivityORM).filter(
            ActivityORM.athlete_id == athlete_id,
            ActivityORM.date >= start,
            ActivityORM.date <= end
        ).order_by(ActivityORM.date).all()
        return [self._to_model(obj) for obj in db_objs]

    def get_recent(self, athlete_id: int, days: int = 28) -> list[Activity]:
        """Get recent activities for an athlete."""
        from datetime import timedelta
        cutoff_date = date.today() - timedelta(days=days)
        db_objs = self.db.query(ActivityORM).filter(
            ActivityORM.athlete_id == athlete_id,
            ActivityORM.date >= cutoff_date
        ).order_by(ActivityORM.date.desc()).all()
        return [self._to_model(obj) for obj in db_objs]


class HealthStatsRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, health_stats: HealthStats) -> HealthStats:
        db_obj = HealthStatsORM(**health_stats.model_dump(exclude={"id"}))
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return HealthStats.model_validate(db_obj, from_attributes=True)

    def get_by_date(self, athlete_id: int, date: date) -> HealthStats | None:
        db_obj = self.db.query(HealthStatsORM).filter(
            HealthStatsORM.athlete_id == athlete_id,
            HealthStatsORM.date == date
        ).first()
        return HealthStats.model_validate(db_obj, from_attributes=True) if db_obj else None

    def upsert(self, health_stats: HealthStats) -> HealthStats:
        """Insert or update health stats by athlete_id and date."""
        existing = self.db.query(HealthStatsORM).filter(
            HealthStatsORM.athlete_id == health_stats.athlete_id,
            HealthStatsORM.date == health_stats.date
        ).first()

        if existing:
            # Update existing record
            for key, value in health_stats.model_dump(exclude={"id"}).items():
                setattr(existing, key, value)
            self.db.commit()
            self.db.refresh(existing)
            return HealthStats.model_validate(existing, from_attributes=True)
        else:
            # Insert new record
            return self.create(health_stats)

    def get_recent(self, athlete_id: int, days: int = 7) -> list[HealthStats]:
        """Get recent health stats for an athlete."""
        from datetime import timedelta
        cutoff_date = date.today() - timedelta(days=days)
        db_objs = self.db.query(HealthStatsORM).filter(
            HealthStatsORM.athlete_id == athlete_id,
            HealthStatsORM.date >= cutoff_date
        ).order_by(HealthStatsORM.date.desc()).all()
        return [HealthStats.model_validate(obj, from_attributes=True) for obj in db_objs]

    def get_latest(self, athlete_id: int) -> HealthStats | None:
        """Get latest health stats for an athlete."""
        db_obj = self.db.query(HealthStatsORM).filter(
            HealthStatsORM.athlete_id == athlete_id
        ).order_by(HealthStatsORM.date.desc()).first()
        return HealthStats.model_validate(db_obj, from_attributes=True) if db_obj else None


class SleepDataRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, sleep_data: SleepData) -> SleepData:
        db_obj = SleepDataORM(**sleep_data.model_dump(exclude={"id"}))
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return SleepData.model_validate(db_obj, from_attributes=True)

    def get_by_date(self, athlete_id: int, date: date) -> SleepData | None:
        db_obj = self.db.query(SleepDataORM).filter(
            SleepDataORM.athlete_id == athlete_id,
            SleepDataORM.date == date
        ).first()
        return SleepData.model_validate(db_obj, from_attributes=True) if db_obj else None

    def upsert(self, sleep_data: SleepData) -> SleepData:
        """Insert or update sleep data by athlete_id and date."""
        existing = self.db.query(SleepDataORM).filter(
            SleepDataORM.athlete_id == sleep_data.athlete_id,
            SleepDataORM.date == sleep_data.date
        ).first()

        if existing:
            # Update existing record
            for key, value in sleep_data.model_dump(exclude={"id"}).items():
                setattr(existing, key, value)
            self.db.commit()
            self.db.refresh(existing)
            return SleepData.model_validate(existing, from_attributes=True)
        else:
            # Insert new record
            return self.create(sleep_data)

    def get_recent(self, athlete_id: int, days: int = 7) -> list[SleepData]:
        """Get recent sleep data for an athlete."""
        from datetime import timedelta
        cutoff_date = date.today() - timedelta(days=days)
        db_objs = self.db.query(SleepDataORM).filter(
            SleepDataORM.athlete_id == athlete_id,
            SleepDataORM.date >= cutoff_date
        ).order_by(SleepDataORM.date.desc()).all()
        return [SleepData.model_validate(obj, from_attributes=True) for obj in db_objs]


class ActivitySplitRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_batch(self, splits: list[ActivitySplit]) -> list[ActivitySplit]:
        """Create multiple splits at once."""
        db_objs = [ActivitySplitORM(**s.model_dump(exclude={"id"})) for s in splits]
        self.db.add_all(db_objs)
        self.db.commit()
        for obj in db_objs:
            self.db.refresh(obj)
        return [ActivitySplit.model_validate(obj, from_attributes=True) for obj in db_objs]

    def get_by_activity(self, activity_id: int) -> list[ActivitySplit]:
        """Get all splits for an activity."""
        db_objs = self.db.query(ActivitySplitORM).filter(
            ActivitySplitORM.activity_id == activity_id
        ).order_by(ActivitySplitORM.split_index).all()
        return [ActivitySplit.model_validate(obj, from_attributes=True) for obj in db_objs]
