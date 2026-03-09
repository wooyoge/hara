"""Goal data model."""

from datetime import date
from enum import Enum
from pydantic import BaseModel, Field


class RaceType(str, Enum):
    """Race distance types."""

    FIVE_K = "5k"
    TEN_K = "10k"
    HALF_MARATHON = "half_marathon"
    MARATHON = "marathon"


class Goal(BaseModel):
    """Training goal."""

    id: int | None = None
    athlete_id: int
    race_type: RaceType
    target_time_seconds: int = Field(gt=0)
    race_date: date
    weeks_to_race: int = Field(gt=0, le=52)
    target_vdot: float | None = Field(None, ge=20, le=85)
    created_at: date | None = None
