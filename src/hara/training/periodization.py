"""Periodization planner for training phases."""

from datetime import date, timedelta
from hara.models import Phase


def plan_phases(total_weeks: int, start_date: date) -> list[dict]:
    """Plan training phases (base/build/peak/taper).

    Distribution:
    - Base: 40% of total weeks
    - Build: 30% of total weeks
    - Peak: 20% of total weeks
    - Taper: 10% of total weeks (minimum 2 weeks)
    """
    taper_weeks = max(2, int(total_weeks * 0.1))
    peak_weeks = max(2, int(total_weeks * 0.2))
    build_weeks = max(2, int(total_weeks * 0.3))
    base_weeks = total_weeks - taper_weeks - peak_weeks - build_weeks

    phases = []
    current_date = start_date

    for phase, weeks in [
        (Phase.BASE, base_weeks),
        (Phase.BUILD, build_weeks),
        (Phase.PEAK, peak_weeks),
        (Phase.TAPER, taper_weeks),
    ]:
        end_date = current_date + timedelta(weeks=weeks)
        phases.append({
            "phase": phase,
            "start_date": current_date,
            "end_date": end_date,
            "weeks": weeks,
        })
        current_date = end_date

    return phases


def calculate_weekly_volume(phase: Phase, base_volume_km: float, week_in_phase: int) -> float:
    """Calculate weekly volume based on phase and progression."""
    multipliers = {
        Phase.BASE: 0.7,
        Phase.BUILD: 0.9,
        Phase.PEAK: 1.0,
        Phase.TAPER: 0.6,
    }

    base = base_volume_km * multipliers[phase]

    # Progressive overload: 10% increase per week in base/build
    if phase in [Phase.BASE, Phase.BUILD]:
        return base * (1 + 0.1 * week_in_phase)

    return base
