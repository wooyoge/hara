"""Watch data models."""

from datetime import date, datetime
from pydantic import BaseModel, Field


class Activity(BaseModel):
    """Running activity from watch."""

    id: int | None = None
    athlete_id: int | None = None
    external_id: str
    date: date
    start_time: datetime
    distance_meters: int = Field(ge=0)
    duration_seconds: int = Field(gt=0)
    avg_pace_mps: float = Field(gt=0)
    avg_hr: int | None = Field(None, ge=50, le=220)
    max_hr: int | None = Field(None, ge=50, le=220)
    elevation_gain_meters: int = Field(ge=0)

    # Training intensity and load
    rpe: int | None = Field(None, ge=1, le=10)
    training_load_tss: int | None = Field(None, ge=0)

    # Pace and HR distribution
    min_pace_mps: float | None = Field(None, gt=0)
    max_pace_mps: float | None = Field(None, gt=0)
    hr_zone_distribution: dict[str, int] | None = None

    # Training type and notes
    workout_type: str | None = None
    notes: str = ""

    # Running dynamics
    cadence_avg: int | None = Field(None, ge=0)

    # Recovery metrics
    recovery_hr: int | None = Field(None, ge=0, le=100)

    # Training effect (Garmin Firstbeat)
    aerobic_training_effect: float | None = Field(None, ge=0, le=5)
    anaerobic_training_effect: float | None = Field(None, ge=0, le=5)

    # Running dynamics (advanced)
    vertical_oscillation_cm: float | None = Field(None, ge=0, le=30)
    stride_length_cm: int | None = Field(None, ge=0, le=300)
    ground_contact_time_ms: int | None = Field(None, ge=0, le=500)


class HealthStats(BaseModel):
    """Daily health statistics."""

    id: int | None = None
    athlete_id: int | None = None
    date: date
    resting_hr: int | None = Field(None, ge=30, le=100)
    hrv: int | None = Field(None, ge=0, le=200)
    stress_level: int | None = Field(None, ge=0, le=100)


class SleepData(BaseModel):
    """Sleep data."""

    id: int | None = None
    athlete_id: int | None = None
    date: date
    duration_seconds: int | None = Field(None, ge=0)
    deep_sleep_seconds: int | None = Field(None, ge=0)
    quality_score: int | None = Field(None, ge=0, le=100)


class ActivitySplit(BaseModel):
    """Activity split/lap data."""

    id: int | None = None
    activity_id: int
    split_index: int = Field(ge=0)
    distance_meters: int = Field(ge=0)
    duration_seconds: int = Field(gt=0)
    avg_pace_mps: float = Field(gt=0)
    avg_hr: int | None = Field(None, ge=50, le=220)
    max_hr: int | None = Field(None, ge=50, le=220)
    elevation_gain_meters: int = Field(default=0, ge=0)
    cadence_avg: int | None = Field(None, ge=0)
