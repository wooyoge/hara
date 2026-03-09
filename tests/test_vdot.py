"""Test VDOT calculations."""

from hara.training import calculate_vdot, predict_race_time


def test_calculate_vdot():
    """Test VDOT calculation from race performance."""
    # 5K in 20:00 should be around VDOT 50
    vdot = calculate_vdot(1200, 5000)
    assert 45 <= vdot <= 55


def test_predict_race_time():
    """Test race time prediction."""
    time = predict_race_time(50, 5000)
    assert 1000 <= time <= 1500


def test_pace_conversion():
    """Test pace conversion."""
    from hara.training import minkm_to_mps, mps_to_minkm

    mps = minkm_to_mps(5.0)  # 5 min/km
    assert 3.0 <= mps <= 3.5

    minkm = mps_to_minkm(3.33)
    assert 4.9 <= minkm <= 5.1
