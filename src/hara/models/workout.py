"""Workout data model."""

from datetime import date, datetime
from enum import Enum
from pydantic import BaseModel, Field


class WorkoutType(str, Enum):
    """Workout types based on Jack Daniels' VDOT system."""

    EASY = "easy"
    LONG = "long"
    RECOVERY = "recovery"
    MARATHON = "marathon"
    THRESHOLD = "threshold"
    INTERVAL = "interval"
    REPETITION = "repetition"
    RACE = "race"
    REST = "rest"


class WorkoutMethod(str, Enum):
    """Specific training methods/techniques."""

    STANDARD = "standard"
    HILL_REPEATS = "hill"
    FARTLEK = "fartlek"
    PROGRESSION = "progression"
    CRUISE_INTERVALS = "cruise"
    YASSO_800 = "yasso"
    TEMPO_RUN = "tempo_run"
    TRACK_INTERVALS = "track"
    STRIDES = "strides"


class IntensityZone(str, Enum):
    """Intensity zones."""

    Z1 = "z1"
    Z2 = "z2"
    Z3 = "z3"
    Z4 = "z4"
    Z5 = "z5"


class WorkoutStep(BaseModel):
    """Single workout step."""

    duration_seconds: int = Field(gt=0)
    target_pace_mps: float | None = Field(None, gt=0)
    target_hr_min: int | None = Field(None, ge=50, le=220)
    target_hr_max: int | None = Field(None, ge=50, le=220)
    intensity_zone: IntensityZone
    description: str


class DailyWorkout(BaseModel):
    """Daily workout."""

    id: int | None = None
    plan_id: int | None = None
    athlete_id: int | None = None
    date: date
    workout_type: WorkoutType
    workout_method: WorkoutMethod | None = None
    steps: list[WorkoutStep]
    total_distance_meters: int = Field(ge=0)
    notes: str = ""
    completed: bool = False
    generation_type: str = "full_plan"
    generated_at: datetime | None = None
