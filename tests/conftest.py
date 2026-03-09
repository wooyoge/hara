"""Test configuration."""

import pytest


@pytest.fixture
def sample_athlete():
    from hara.models import Athlete
    from datetime import date

    return Athlete(
        name="Test Runner",
        birth_date=date(1990, 1, 1),
        max_hr=190,
        resting_hr=50,
        current_vdot=50.0,
    )
