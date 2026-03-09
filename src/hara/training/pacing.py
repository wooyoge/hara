"""Pace conversion and zone calculations."""


def minkm_to_mps(min_per_km: float) -> float:
    """Convert min/km to m/s."""
    return 1000 / (min_per_km * 60)


def mps_to_minkm(mps: float) -> float:
    """Convert m/s to min/km."""
    return 1000 / (mps * 60)


def calculate_pace_zones(vdot: float) -> dict[str, tuple[float, float]]:
    """Calculate training pace zones in m/s based on VDOT.

    Returns zones: easy, marathon, threshold, interval, repetition
    """
    # Base paces from VDOT (simplified formulas)
    threshold_pace = 3.5 + (vdot - 30) * 0.08  # m/s

    return {
        "easy": (threshold_pace * 0.65, threshold_pace * 0.78),
        "marathon": (threshold_pace * 0.82, threshold_pace * 0.88),
        "threshold": (threshold_pace * 0.88, threshold_pace * 0.92),
        "interval": (threshold_pace * 0.96, threshold_pace * 1.0),
        "repetition": (threshold_pace * 1.05, threshold_pace * 1.12),
    }


def calculate_hr_zones(max_hr: int) -> dict[str, tuple[int, int]]:
    """Calculate heart rate zones."""
    return {
        "z1": (int(max_hr * 0.50), int(max_hr * 0.60)),
        "z2": (int(max_hr * 0.60), int(max_hr * 0.70)),
        "z3": (int(max_hr * 0.70), int(max_hr * 0.80)),
        "z4": (int(max_hr * 0.80), int(max_hr * 0.90)),
        "z5": (int(max_hr * 0.90), int(max_hr * 1.00)),
    }
