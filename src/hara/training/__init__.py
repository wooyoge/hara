"""Training science module."""

from .vdot import calculate_vdot, predict_race_time
from .pacing import minkm_to_mps, mps_to_minkm, calculate_pace_zones, calculate_hr_zones
from .periodization import plan_phases, calculate_weekly_volume
from .zones import *

__all__ = [
    "calculate_vdot",
    "predict_race_time",
    "minkm_to_mps",
    "mps_to_minkm",
    "calculate_pace_zones",
    "calculate_hr_zones",
    "plan_phases",
    "calculate_weekly_volume",
]
