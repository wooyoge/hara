"""Test complete CLI flow."""

from datetime import date
from hara.db import SessionLocal
from hara.db.repositories import AthleteRepository, GoalRepository
from hara.models import Athlete, Goal, RaceType

# Setup test data
db = SessionLocal()
athlete_repo = AthleteRepository(db)
goal_repo = GoalRepository(db)

# 1. Create athlete
athlete = Athlete(
    name="Test Runner",
    birth_date=date(1990, 1, 1),
    max_hr=190,
    resting_hr=50,
    current_vdot=50.0
)
athlete = athlete_repo.create(athlete)
print(f"✅ Created athlete: {athlete.name} (VDOT {athlete.current_vdot})")

# 2. Create goal
goal = Goal(
    athlete_id=athlete.id,
    race_type=RaceType.MARATHON,
    target_time_seconds=12600,  # 3:30:00
    race_date=date.today().replace(month=date.today().month + 3),
    weeks_to_race=12
)
goal = goal_repo.create(goal)
print(f"✅ Created goal: {goal.race_type.value} in {goal.target_time_seconds}s")

db.close()

print("\n🎯 Test data ready. Now run:")
print("  hara plan generate")
print("  hara plan today")
