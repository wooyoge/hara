"""Training plan JSON schema."""

from pydantic import BaseModel


class WorkoutSchema(BaseModel):
    """Single workout in AI-generated plan."""

    day: int
    type: str
    distance_meters: int
    pace_zone: str
    notes: str


class WeekSchema(BaseModel):
    """Weekly training block."""

    week_number: int
    phase: str
    workouts: list[WorkoutSchema]


class TrainingPlanSchema(BaseModel):
    """Complete training plan from AI."""

    weeks: list[WeekSchema]
