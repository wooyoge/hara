"""Test FIT workout file generation."""

from datetime import date
from pathlib import Path
from hara.models import DailyWorkout, WorkoutStep, WorkoutType, IntensityZone
from hara.fit.writer import write_fit_workout

# Create a sample workout
workout = DailyWorkout(
    plan_id=1,
    date=date(2026, 3, 5),
    workout_type=WorkoutType.INTERVAL,
    total_distance_meters=8000,
    steps=[
        WorkoutStep(
            duration_seconds=600,
            target_pace_mps=3.0,
            intensity_zone=IntensityZone.Z2,
            description="Warm up 10min easy"
        ),
        WorkoutStep(
            duration_seconds=300,
            target_pace_mps=4.5,
            intensity_zone=IntensityZone.Z4,
            description="5min @ threshold"
        ),
        WorkoutStep(
            duration_seconds=180,
            target_pace_mps=2.5,
            intensity_zone=IntensityZone.Z1,
            description="3min recovery"
        ),
        WorkoutStep(
            duration_seconds=600,
            target_pace_mps=3.0,
            intensity_zone=IntensityZone.Z2,
            description="Cool down 10min easy"
        ),
    ],
    notes="Threshold workout"
)

# Write FIT file
output_path = Path("/tmp/test_workout.fit")
success = write_fit_workout(workout, output_path)

if success:
    print(f"✅ FIT file generated: {output_path}")
    print(f"   File size: {output_path.stat().st_size} bytes")
    print(f"   Workout: {workout.workout_type.value}")
    print(f"   Steps: {len(workout.steps)}")
else:
    print("❌ Failed to generate FIT file")
