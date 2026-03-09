"""VDOT calculator based on Daniels' Running Formula."""

from hara.models import RaceType

# VDOT table: (time_seconds, distance_meters) -> VDOT
# Simplified table for common race distances
VDOT_TABLE = {
    30: [(2100, 5000), (4380, 10000), (9720, 21097), (20520, 42195)],
    35: [(1740, 5000), (3600, 10000), (7920, 21097), (16560, 42195)],
    40: [(1500, 5000), (3120, 10000), (6840, 21097), (14220, 42195)],
    45: [(1320, 5000), (2760, 10000), (6060, 21097), (12540, 42195)],
    50: [(1176, 5000), (2460, 10000), (5400, 21097), (11160, 42195)],
    55: [(1068, 5000), (2220, 10000), (4860, 21097), (10020, 42195)],
    60: [(978, 5000), (2040, 10000), (4440, 21097), (9120, 42195)],
    65: [(906, 5000), (1884, 10000), (4104, 21097), (8400, 42195)],
    70: [(846, 5000), (1752, 10000), (3816, 21097), (7800, 42195)],
    75: [(792, 5000), (1644, 10000), (3576, 21097), (7296, 42195)],
}

# Race type to distance mapping
RACE_DISTANCES = {
    RaceType.FIVE_K: 5000,
    RaceType.TEN_K: 10000,
    RaceType.HALF_MARATHON: 21097,
    RaceType.MARATHON: 42195,
}


def calculate_vdot_from_race(race_type: RaceType, time_seconds: int) -> float:
    """Calculate VDOT from race type and time."""
    distance_meters = RACE_DISTANCES[race_type]
    return calculate_vdot(time_seconds, distance_meters)


def calculate_vdot(time_seconds: int, distance_meters: int) -> float:
    """Calculate VDOT from race performance using linear interpolation."""
    pace_mps = distance_meters / time_seconds

    # Find closest VDOT values
    for vdot in sorted(VDOT_TABLE.keys()):
        for ref_time, ref_dist in VDOT_TABLE[vdot]:
            if ref_dist == distance_meters:
                ref_pace = ref_dist / ref_time
                if pace_mps <= ref_pace:
                    return float(vdot)

    # Linear interpolation between two closest VDOTs
    vdots = sorted(VDOT_TABLE.keys())
    for i in range(len(vdots) - 1):
        v1, v2 = vdots[i], vdots[i + 1]
        for t1, d1 in VDOT_TABLE[v1]:
            if d1 == distance_meters:
                for t2, d2 in VDOT_TABLE[v2]:
                    if d2 == distance_meters:
                        if t2 <= time_seconds <= t1:
                            ratio = (time_seconds - t2) / (t1 - t2)
                            return v2 + ratio * (v1 - v2)

    return 30.0  # Default minimum


def predict_race_time(vdot: float, distance_meters: int) -> int:
    """Predict race time for a given VDOT and distance."""
    vdot_int = int(vdot)
    if vdot_int not in VDOT_TABLE:
        vdot_int = min(VDOT_TABLE.keys(), key=lambda x: abs(x - vdot))

    for time_sec, dist in VDOT_TABLE[vdot_int]:
        if dist == distance_meters:
            return time_sec

    return int(distance_meters / 3.5)  # Fallback
