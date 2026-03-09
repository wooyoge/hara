"""Data models."""

from .athlete import Athlete
from .goal import Goal, RaceType
from .plan import TrainingPlan, Phase, PaceZones
from .workout import DailyWorkout, WorkoutStep, WorkoutType, WorkoutMethod, IntensityZone
from .watch_data import Activity, HealthStats, SleepData, ActivitySplit

__all__ = [
    "Athlete",
    "Goal",
    "RaceType",
    "TrainingPlan",
    "Phase",
    "PaceZones",
    "DailyWorkout",
    "WorkoutStep",
    "WorkoutType",
    "WorkoutMethod",
    "IntensityZone",
    "Activity",
    "HealthStats",
    "SleepData",
    "ActivitySplit",
]
