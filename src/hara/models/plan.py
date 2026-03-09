"""Training plan data model."""

from datetime import date
from enum import Enum
from pydantic import BaseModel, Field


class Phase(str, Enum):
    """Training phases."""

    BASE = "base"
    BUILD = "build"
    PEAK = "peak"
    TAPER = "taper"


class PaceZones(BaseModel):
    """Pace zones in m/s."""

    easy: tuple[float, float]
    marathon: tuple[float, float]
    threshold: tuple[float, float]
    interval: tuple[float, float]
    repetition: tuple[float, float]


class TrainingPlan(BaseModel):
    """Training plan."""

    id: int | None = None
    goal_id: int
    start_date: date
    end_date: date
    total_weeks: int = Field(gt=0)
    pace_zones: PaceZones
    created_at: date | None = None
