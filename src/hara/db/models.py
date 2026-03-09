"""SQLAlchemy ORM models."""

from datetime import date, datetime
from sqlalchemy import Date, DateTime, Integer, String, Float, Boolean, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from hara.db.database import Base
from hara.models import RaceType, Phase, WorkoutType, IntensityZone


class AthleteORM(Base):
    __tablename__ = "athletes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    birth_date: Mapped[date] = mapped_column(Date)
    height_cm: Mapped[float] = mapped_column(Float)
    weight_kg: Mapped[float] = mapped_column(Float)
    max_hr: Mapped[int] = mapped_column(Integer)
    resting_hr: Mapped[int | None] = mapped_column(Integer)
    vo2_max: Mapped[float | None] = mapped_column(Float)
    current_vdot: Mapped[float | None] = mapped_column(Float)
    language: Mapped[str] = mapped_column(String(10), default="en")
    created_at: Mapped[date] = mapped_column(Date, default=date.today)


class GoalORM(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"))
    race_type: Mapped[RaceType] = mapped_column(SQLEnum(RaceType, values_callable=lambda x: [e.value for e in x]))
    target_time_seconds: Mapped[int] = mapped_column(Integer)
    race_date: Mapped[date] = mapped_column(Date)
    weeks_to_race: Mapped[int] = mapped_column(Integer)
    target_vdot: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[date] = mapped_column(Date, default=date.today)


class TrainingPlanORM(Base):
    __tablename__ = "training_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("goals.id"))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    total_weeks: Mapped[int] = mapped_column(Integer)
    pace_zones_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[date] = mapped_column(Date, default=date.today)


class DailyWorkoutORM(Base):
    __tablename__ = "daily_workouts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int | None] = mapped_column(ForeignKey("training_plans.id"))
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"))
    date: Mapped[date] = mapped_column(Date)
    workout_type: Mapped[WorkoutType] = mapped_column(SQLEnum(WorkoutType, values_callable=lambda x: [e.value for e in x]))
    workout_method: Mapped[str | None] = mapped_column(String(20))
    steps_json: Mapped[str] = mapped_column(Text)
    total_distance_meters: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str] = mapped_column(Text, default="")
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    generation_type: Mapped[str] = mapped_column(String(20), default='full_plan')
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ActivityORM(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"))
    external_id: Mapped[str] = mapped_column(String(100), unique=True)
    date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[datetime] = mapped_column(DateTime)
    distance_meters: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    avg_pace_mps: Mapped[float] = mapped_column(Float)
    avg_hr: Mapped[int | None] = mapped_column(Integer)
    max_hr: Mapped[int | None] = mapped_column(Integer)
    elevation_gain_meters: Mapped[int] = mapped_column(Integer)
    rpe: Mapped[int | None] = mapped_column(Integer)
    training_load_tss: Mapped[int | None] = mapped_column(Integer)
    min_pace_mps: Mapped[float | None] = mapped_column(Float)
    max_pace_mps: Mapped[float | None] = mapped_column(Float)
    hr_zone_distribution_json: Mapped[str | None] = mapped_column(Text)
    workout_type: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str] = mapped_column(Text, default="")
    cadence_avg: Mapped[int | None] = mapped_column(Integer)
    recovery_hr: Mapped[int | None] = mapped_column(Integer)
    aerobic_training_effect: Mapped[float | None] = mapped_column(Float)
    anaerobic_training_effect: Mapped[float | None] = mapped_column(Float)
    vertical_oscillation_cm: Mapped[float | None] = mapped_column(Float)
    stride_length_cm: Mapped[int | None] = mapped_column(Integer)
    ground_contact_time_ms: Mapped[int | None] = mapped_column(Integer)


class HealthStatsORM(Base):
    __tablename__ = "health_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"))
    date: Mapped[date] = mapped_column(Date)
    resting_hr: Mapped[int | None] = mapped_column(Integer)
    hrv: Mapped[int | None] = mapped_column(Integer)
    stress_level: Mapped[int | None] = mapped_column(Integer)


class SleepDataORM(Base):
    __tablename__ = "sleep_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id"))
    date: Mapped[date] = mapped_column(Date)
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    deep_sleep_seconds: Mapped[int | None] = mapped_column(Integer)
    quality_score: Mapped[int | None] = mapped_column(Integer)


class ActivitySplitORM(Base):
    __tablename__ = "activity_splits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"))
    split_index: Mapped[int] = mapped_column(Integer)
    distance_meters: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    avg_pace_mps: Mapped[float] = mapped_column(Float)
    avg_hr: Mapped[int | None] = mapped_column(Integer)
    max_hr: Mapped[int | None] = mapped_column(Integer)
    elevation_gain_meters: Mapped[int] = mapped_column(Integer, default=0)
    cadence_avg: Mapped[int | None] = mapped_column(Integer)
