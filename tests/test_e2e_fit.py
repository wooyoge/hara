"""End-to-end test: Generate plan and export FIT file."""

from datetime import date, timedelta
from pathlib import Path
from hara.models import Athlete, Goal, RaceType, DailyWorkout, WorkoutStep, WorkoutType, IntensityZone
from hara.training.vdot import calculate_vdot
from hara.training.pacing import calculate_pace_zones
from hara.fit.writer import write_fit_workout

# 1. Create athlete
athlete = Athlete(
    id=1,
    name="Test Runner",
    birth_date=date(1990, 1, 1),
    max_hr=190,
    resting_hr=50,
    current_vdot=50.0
)

# 2. Calculate pace zones
zones = calculate_pace_zones(athlete.current_vdot)
print(f"✅ Pace zones calculated for VDOT {athlete.current_vdot}")
print(f"   Easy: {zones['easy'][0]:.2f}-{zones['easy'][1]:.2f} m/s")
print(f"   Threshold: {zones['threshold'][0]:.2f}-{zones['threshold'][1]:.2f} m/s")

# 3. Create a sample workout
workout = DailyWorkout(
    plan_id=1,
    date=date.today(),
    workout_type=WorkoutType.TEMPO,
    total_distance_meters=10000,
    steps=[
        WorkoutStep(
            duration_seconds=600,
            target_pace_mps=zones['easy'][0],
            intensity_zone=IntensityZone.Z2,
            description="Warm up 10min easy"
        ),
        WorkoutStep(
            duration_seconds=1200,
            target_pace_mps=zones['threshold'][0],
            intensity_zone=IntensityZone.Z4,
            description="20min @ threshold"
        ),
        WorkoutStep(
            duration_seconds=600,
            target_pace_mps=zones['easy'][0],
            intensity_zone=IntensityZone.Z2,
            description="Cool down 10min easy"
        ),
    ],
    notes="Tempo run"
)

print(f"\n✅ Workout created: {workout.workout_type.value}")
print(f"   Steps: {len(workout.steps)}")
print(f"   Total distance: {workout.total_distance_meters}m")

# 4. Export to FIT file
output_path = Path("/tmp/tempo_workout.fit")
success = write_fit_workout(workout, output_path)

if success:
    print(f"\n✅ FIT file exported: {output_path}")
    print(f"   File size: {output_path.stat().st_size} bytes")
    print(f"\n🎉 End-to-end test passed!")
else:
    print(f"\n❌ Failed to export FIT file")
