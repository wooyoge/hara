"""FIT file converter utilities."""


def convert_pace_to_fit_speed(pace_mps: float) -> int:
    """Convert pace (m/s) to FIT speed (mm/s)."""
    return int(pace_mps * 1000)


def convert_hr_to_fit(hr_bpm: int) -> int:
    """Convert heart rate to FIT format."""
    return hr_bpm
