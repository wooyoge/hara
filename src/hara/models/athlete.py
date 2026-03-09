"""Athlete data model."""

from datetime import date
from pydantic import BaseModel, Field


class Athlete(BaseModel):
    """Athlete profile."""

    id: int | None = None
    name: str
    birth_date: date
    height_cm: float = Field(ge=100, le=250, description="Height in centimeters")
    weight_kg: float = Field(ge=30, le=200, description="Weight in kilograms")
    max_hr: int = Field(ge=100, le=220, description="Maximum heart rate (required)")
    resting_hr: int | None = Field(None, ge=30, le=100)
    vo2_max: float | None = Field(None, ge=20, le=85, description="VO2 max from Garmin")
    current_vdot: float | None = Field(None, ge=20, le=85)
    language: str = "en"
    created_at: date | None = None
