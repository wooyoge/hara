"""Planner service - orchestrates training plan generation."""

import logging
from datetime import date, timedelta
from hara.ai import AIEngine
from hara.db.repositories import (
    GoalRepository,
    TrainingPlanRepository,
    DailyWorkoutRepository,
    AthleteRepository,
    ActivityRepository,
    HealthStatsRepository,
    SleepDataRepository,
)
from hara.models import TrainingPlan, DailyWorkout, WorkoutStep, WorkoutType, WorkoutMethod, IntensityZone, Athlete, Goal, PaceZones
from hara.training import calculate_pace_zones, plan_phases

logger = logging.getLogger(__name__)


class Planner:
    """Training plan generation service."""

    def __init__(
        self,
        goal_repo: GoalRepository,
        plan_repo: TrainingPlanRepository,
        workout_repo: DailyWorkoutRepository,
        athlete_repo: AthleteRepository,
        activity_repo: ActivityRepository,
        health_repo: HealthStatsRepository,
        sleep_repo: SleepDataRepository,
    ):
        self.goal_repo = goal_repo
        self.plan_repo = plan_repo
        self.workout_repo = workout_repo
        self.athlete_repo = athlete_repo
        self.activity_repo = activity_repo
        self.health_repo = health_repo
        self.sleep_repo = sleep_repo
        self.ai_engine = AIEngine()

    async def generate_plan(self, goal_id: int) -> TrainingPlan:
        """Generate complete training plan."""
        logger.info(f"Starting plan generation for goal_id={goal_id}")

        # Get goal
        goal = self.goal_repo.get(goal_id)
        if not goal:
            raise ValueError("Goal not found")

        logger.info(f"Goal: {goal.race_type.value}, target={goal.target_time_seconds}s, VDOT={goal.target_vdot}")

        # Get athlete
        athlete = self.athlete_repo.get(goal.athlete_id)
        if not athlete:
            raise ValueError("Athlete not found")

        logger.info(f"Athlete: {athlete.name}, max_hr={athlete.max_hr}, current_vdot={athlete.current_vdot}")

        # Delete old plans for this goal
        logger.info("Deleting old plans...")
        self.plan_repo.delete_by_goal(goal_id)

        # Calculate pace zones
        logger.info("Calculating pace zones...")
        pace_zones_dict = calculate_pace_zones(goal.target_vdot)
        pace_zones = PaceZones(**pace_zones_dict)
        logger.info(f"Pace zones calculated: easy={pace_zones.easy}, threshold={pace_zones.threshold}")

        # Create plan
        start_date = date.today()
        end_date = goal.race_date
        plan = TrainingPlan(
            goal_id=goal_id,
            start_date=start_date,
            end_date=end_date,
            total_weeks=goal.weeks_to_race,
            pace_zones=pace_zones,
        )
        plan = self.plan_repo.create(plan)
        logger.info(f"Training plan created: id={plan.id}, weeks={plan.total_weeks}")

        # Gather context data
        logger.info("Gathering context data...")

        # Recent activities (last 4 weeks)
        recent_activities = self.activity_repo.get_recent(goal.athlete_id, days=28)
        logger.info(f"Found {len(recent_activities)} activities in last 28 days")

        if recent_activities:
            total_distance = sum(a.distance_meters for a in recent_activities) / 1000
            avg_pace = sum(a.avg_pace_mps for a in recent_activities) / len(recent_activities)
            logger.info(f"  Total distance: {total_distance:.1f}km, Avg pace: {avg_pace:.2f}m/s")

        # Recent health stats (last 7 days)
        health_stats = self.health_repo.get_recent(goal.athlete_id, days=7)
        logger.info(f"Found {len(health_stats)} health records in last 7 days")

        if health_stats:
            avg_resting_hr = sum(h.resting_hr for h in health_stats if h.resting_hr) / len([h for h in health_stats if h.resting_hr])
            avg_hrv = sum(h.hrv for h in health_stats if h.hrv) / len([h for h in health_stats if h.hrv]) if any(h.hrv for h in health_stats) else None
            hrv_str = f"{avg_hrv:.1f}" if avg_hrv else "N/A"
            logger.info(f"  Avg resting HR: {avg_resting_hr:.1f}, Avg HRV: {hrv_str}")

        # Recent sleep data (last 7 days)
        sleep_data = self.sleep_repo.get_recent(goal.athlete_id, days=7)
        logger.info(f"Found {len(sleep_data)} sleep records in last 7 days")

        if sleep_data:
            avg_sleep_hours = sum(s.duration_seconds for s in sleep_data) / len(sleep_data) / 3600
            avg_quality = sum(s.quality_score for s in sleep_data if s.quality_score) / len([s for s in sleep_data if s.quality_score]) if any(s.quality_score for s in sleep_data) else None
            quality_str = f"{avg_quality:.1f}" if avg_quality else "N/A"
            logger.info(f"  Avg sleep: {avg_sleep_hours:.1f}h, Avg quality: {quality_str}")

        # Build context
        context = {
            "goal": goal,
            "athlete": athlete,
            "recent_activities": recent_activities,
            "health": health_stats,
            "sleep": sleep_data,
        }

        # Generate workouts via AI
        logger.info("Calling AI to generate training plan...")
        ai_plan = await self.ai_engine.generate_plan(context)
        logger.info(f"AI generated plan with {len(ai_plan.weeks)} weeks")

        # Convert AI plan to daily workouts
        logger.info("Converting AI plan to daily workouts...")
        current_date = start_date
        workout_count = 0

        for week_idx, week in enumerate(ai_plan.weeks, 1):
            logger.info(f"Processing week {week_idx}: {len(week.workouts)} workouts")

            for workout_data in week.workouts:
                # Convert workout type to lowercase and normalize
                workout_type_str = workout_data.type.lower()
                # Handle plural forms
                if workout_type_str == 'intervals':
                    workout_type_str = 'interval'
                elif workout_type_str == 'repetitions':
                    workout_type_str = 'repetition'
                # Map aliases
                elif workout_type_str in ['quality', 'tempo']:
                    workout_type_str = 'threshold'
                elif workout_type_str in ['race_pace', 'mp']:
                    workout_type_str = 'marathon'

                # Parse workout method
                workout_method = None
                if hasattr(workout_data, 'method') and workout_data.method:
                    method_str = workout_data.method.lower()
                    if method_str != 'standard':
                        try:
                            workout_method = WorkoutMethod(method_str)
                        except ValueError:
                            logger.warning(f"Invalid workout method: {method_str}, using None")

                logger.info(f"Converting workout type: '{workout_data.type}' -> '{workout_type_str}', method: {workout_method}")
                logger.info(f"Creating workout for date {current_date + timedelta(days=workout_data.day - 1)}")

                # Rest days have no steps
                steps = []
                if workout_type_str != 'rest':
                    # Map AI pace zones to available zones
                    pace_zone = workout_data.pace_zone.lower()
                    if pace_zone in ['tempo', 'threshold', 'interval', 'marathon']:
                        pace_zone = 'threshold'
                    else:
                        pace_zone = 'easy'

                    steps = [
                        WorkoutStep(
                            duration_seconds=workout_data.distance_meters // 4,
                            target_pace_mps=pace_zones_dict[pace_zone][0],
                            target_hr_min=None,
                            target_hr_max=None,
                            intensity_zone=IntensityZone.Z2,
                            description=workout_data.notes,
                        )
                    ]

                workout = DailyWorkout(
                    plan_id=plan.id,
                    date=current_date + timedelta(days=workout_data.day - 1),
                    workout_type=WorkoutType(workout_type_str),
                    workout_method=workout_method,
                    steps=steps,
                    total_distance_meters=workout_data.distance_meters,
                    notes=workout_data.notes,
                )
                self.workout_repo.create(workout)
                workout_count += 1

            current_date += timedelta(weeks=1)

        logger.info(f"✅ Plan generation complete: {workout_count} workouts created")
        return plan

    async def generate_today(self, athlete_id: int) -> DailyWorkout:
        """Generate today's training recommendation."""
        today = date.today()

        # Check existing
        existing = self.workout_repo.get_by_athlete_date(athlete_id, today)
        if existing:
            if self._should_regenerate(athlete_id, existing):
                logger.info("Health data changed significantly")
                existing.notes = "⚠️ Health data changed - consider regenerating"
            return existing

        # Build context
        athlete = self.athlete_repo.get(athlete_id)
        goal = self.goal_repo.get_active(athlete_id)
        if not goal:
            raise ValueError("No active goal found")

        yesterday = today - timedelta(days=1)
        yesterday_workout = self.workout_repo.get_by_athlete_date(athlete_id, yesterday)
        yesterday_activity = self.activity_repo.get_by_date(athlete_id, yesterday)
        health = self.health_repo.get_latest(athlete_id)

        context = {
            "athlete": athlete,
            "goal": goal,
            "yesterday_workout": yesterday_workout,
            "yesterday_activity": yesterday_activity,
            "health": health,
        }

        # AI generate
        ai_workout = await self.ai_engine.generate_today(context)

        # Normalize workout type
        workout_type_str = ai_workout["type"].lower()
        if workout_type_str == 'intervals':
            workout_type_str = 'interval'
        elif workout_type_str == 'repetitions':
            workout_type_str = 'repetition'
        elif workout_type_str in ['quality', 'tempo']:
            workout_type_str = 'threshold'
        elif workout_type_str in ['race_pace', 'mp']:
            workout_type_str = 'marathon'

        # Parse workout method
        workout_method = None
        if "method" in ai_workout and ai_workout["method"]:
            method_str = ai_workout["method"].lower()
            if method_str != 'standard':
                try:
                    workout_method = WorkoutMethod(method_str)
                except ValueError:
                    logger.warning(f"Invalid workout method: {method_str}, using None")

        # Save
        pace_zones = calculate_pace_zones(goal.target_vdot)

        steps = []
        if workout_type_str != "rest":
            phases = ai_workout.get("phases", [])
            if phases:
                for phase in phases:
                    if phase.get("type") == "intervals":
                        intervals = phase["intervals"]
                        base_distance = phase.get("distance_meters", 0) - intervals["reps"] * intervals["distance_meters"]
                        if base_distance > 0:
                            steps.append(WorkoutStep(
                                duration_seconds=int(base_distance * phase["pace_per_km_seconds"] / 1000),
                                target_pace_mps=1000 / phase["pace_per_km_seconds"],
                                target_hr_min=self._parse_hr_zone(phase.get("hr_zone"), athlete)[0],
                                target_hr_max=self._parse_hr_zone(phase.get("hr_zone"), athlete)[1],
                                intensity_zone=self._map_hr_to_intensity(phase.get("hr_zone")),
                                description=f"{phase['name']}: {phase.get('notes', '')}"
                            ))
                        for rep in range(intervals["reps"]):
                            steps.append(WorkoutStep(
                                duration_seconds=int(intervals["distance_meters"] * intervals["pace_per_km_seconds"] / 1000),
                                target_pace_mps=1000 / intervals["pace_per_km_seconds"],
                                target_hr_min=self._parse_hr_zone(intervals.get("hr_zone"), athlete)[0],
                                target_hr_max=self._parse_hr_zone(intervals.get("hr_zone"), athlete)[1],
                                intensity_zone=self._map_hr_to_intensity(intervals.get("hr_zone")),
                                description=f"{phase['name']} 第{rep+1}组: {intervals['distance_meters']}m @ {intervals['pace_per_km_seconds']//60}:{intervals['pace_per_km_seconds']%60:02d}/km"
                            ))
                            if rep < intervals["reps"] - 1:
                                steps.append(WorkoutStep(
                                    duration_seconds=intervals["recovery_seconds"],
                                    target_pace_mps=None,
                                    target_hr_min=None,
                                    target_hr_max=None,
                                    intensity_zone=IntensityZone.Z1,
                                    description=f"恢复: {intervals.get('recovery_type', '慢跑')} {intervals['recovery_seconds']}秒"
                                ))
                    else:
                        steps.append(WorkoutStep(
                            duration_seconds=int(phase["distance_meters"] * phase["pace_per_km_seconds"] / 1000),
                            target_pace_mps=1000 / phase["pace_per_km_seconds"],
                            target_hr_min=self._parse_hr_zone(phase.get("hr_zone"), athlete)[0],
                            target_hr_max=self._parse_hr_zone(phase.get("hr_zone"), athlete)[1],
                            intensity_zone=self._map_hr_to_intensity(phase.get("hr_zone")),
                            description=f"{phase['name']}: {phase.get('notes', '')}"
                        ))
            else:
                pace_zone = ai_workout.get("pace_zone", "easy")
                if pace_zone not in ["easy", "threshold"]:
                    pace_zone = "easy"
                steps = [WorkoutStep(
                    duration_seconds=ai_workout.get("distance_meters", ai_workout.get("total_distance_meters", 0)) // 4,
                    target_pace_mps=pace_zones[pace_zone][0],
                    target_hr_min=None,
                    target_hr_max=None,
                    intensity_zone=IntensityZone.Z2,
                    description=ai_workout.get("notes", ai_workout.get("summary", "")),
                )]

        workout = DailyWorkout(
            plan_id=None,
            athlete_id=athlete_id,
            date=today,
            generation_type='daily',
            workout_type=WorkoutType(workout_type_str),
            workout_method=workout_method,
            steps=steps,
            total_distance_meters=ai_workout.get("total_distance_meters", ai_workout.get("distance_meters", 0)),
            notes=ai_workout.get("summary", ai_workout.get("notes", "")),
        )
        return self.workout_repo.create(workout)

    async def generate_week(self, athlete_id: int) -> list[DailyWorkout]:
        """Generate this week's training plan (7 days from today)."""
        start_date = date.today()
        end_date = start_date + timedelta(days=6)

        # Check existing
        existing = self.workout_repo.get_range(athlete_id, start_date, end_date)
        if len(existing) == 7:
            return existing

        # Build context
        athlete = self.athlete_repo.get(athlete_id)
        goal = self.goal_repo.get_active(athlete_id)
        if not goal:
            raise ValueError("No active goal found")

        recent_activities = self.activity_repo.get_recent(athlete_id, days=7)
        health = self.health_repo.get_recent(athlete_id, days=7)

        # Get planned workouts for comparison
        week_ago = start_date - timedelta(days=7)
        planned_workouts = self.workout_repo.get_range(athlete_id, week_ago, start_date)

        # Calculate metrics
        total_tss = sum(a.training_load_tss or 0 for a in recent_activities)
        rpe_values = [a.rpe for a in recent_activities if a.rpe]
        avg_rpe = sum(rpe_values) / len(rpe_values) if rpe_values else 0

        # Recovery metrics
        recovery_hrs = [a.recovery_hr for a in recent_activities if a.recovery_hr]
        avg_recovery_hr = sum(recovery_hrs) / len(recovery_hrs) if recovery_hrs else None

        aerobic_tes = [a.aerobic_training_effect for a in recent_activities if a.aerobic_training_effect]
        avg_aerobic_te = sum(aerobic_tes) / len(aerobic_tes) if aerobic_tes else None

        # HR zone distribution
        total_z1 = sum(a.hr_zone_distribution.get('z1', 0) for a in recent_activities if a.hr_zone_distribution)
        total_z2 = sum(a.hr_zone_distribution.get('z2', 0) for a in recent_activities if a.hr_zone_distribution)
        total_z3 = sum(a.hr_zone_distribution.get('z3', 0) for a in recent_activities if a.hr_zone_distribution)
        total_z4 = sum(a.hr_zone_distribution.get('z4', 0) for a in recent_activities if a.hr_zone_distribution)
        total_z5 = sum(a.hr_zone_distribution.get('z5', 0) for a in recent_activities if a.hr_zone_distribution)
        total_time = total_z1 + total_z2 + total_z3 + total_z4 + total_z5

        z12_pct = (total_z1 + total_z2) / total_time * 100 if total_time > 0 else None
        z3_pct = total_z3 / total_time * 100 if total_time > 0 else None
        z45_pct = (total_z4 + total_z5) / total_time * 100 if total_time > 0 else None

        non_rest_planned = [w for w in planned_workouts if w.workout_type != WorkoutType.REST]
        completion_rate = len(recent_activities) / len(non_rest_planned) * 100 if non_rest_planned else 0

        context = {
            "athlete": athlete,
            "goal": goal,
            "start_date": start_date,
            "recent_activities": recent_activities,
            "health": health,
            "total_tss": total_tss,
            "avg_rpe": avg_rpe,
            "completion_rate": completion_rate,
            "avg_recovery_hr": avg_recovery_hr,
            "avg_aerobic_te": avg_aerobic_te,
            "z12_pct": z12_pct,
            "z3_pct": z3_pct,
            "z45_pct": z45_pct,
        }

        # AI generate
        ai_workouts = await self.ai_engine.generate_week(context)

        # Save
        pace_zones = calculate_pace_zones(goal.target_vdot)
        workouts = []

        for ai_workout in ai_workouts:
            workout_date = start_date + timedelta(days=ai_workout["day"] - 1)

            # Normalize workout type
            workout_type_str = ai_workout["type"].lower()
            if workout_type_str == 'intervals':
                workout_type_str = 'interval'
            elif workout_type_str == 'repetitions':
                workout_type_str = 'repetition'
            elif workout_type_str in ['quality', 'tempo']:
                workout_type_str = 'threshold'
            elif workout_type_str in ['race_pace', 'mp']:
                workout_type_str = 'marathon'

            # Parse workout method
            workout_method = None
            if "method" in ai_workout and ai_workout["method"]:
                method_str = ai_workout["method"].lower()
                if method_str != 'standard':
                    try:
                        workout_method = WorkoutMethod(method_str)
                    except ValueError:
                        logger.warning(f"Invalid workout method: {method_str}, using None")

            pace_zone = ai_workout.get("pace_zone", "easy")
            if pace_zone not in ["easy", "threshold"]:
                pace_zone = "easy"

            steps = []
            if workout_type_str != "rest":
                steps = [
                    WorkoutStep(
                        duration_seconds=ai_workout["distance_meters"] // 4,
                        target_pace_mps=pace_zones[pace_zone][0],
                        target_hr_min=None,
                        target_hr_max=None,
                        intensity_zone=IntensityZone.Z2,
                        description=ai_workout["notes"],
                    )
                ]

            workout = DailyWorkout(
                plan_id=None,
                athlete_id=athlete_id,
                date=workout_date,
                generation_type='weekly',
                workout_type=WorkoutType(workout_type_str),
                workout_method=workout_method,
                steps=steps,
                total_distance_meters=ai_workout["distance_meters"],
                notes=ai_workout["notes"],
            )
            workouts.append(self.workout_repo.create(workout))

        return workouts

    def _should_regenerate(self, athlete_id: int, existing: DailyWorkout) -> bool:
        """Check if workout should be regenerated based on health changes."""
        if not existing.generated_at:
            return False

        latest_health = self.health_repo.get_latest(athlete_id)
        gen_health = self.health_repo.get_by_date(athlete_id, existing.generated_at.date() if hasattr(existing.generated_at, 'date') else existing.generated_at)

        if not latest_health or not gen_health:
            return False

        # Resting HR increased 10+ bpm
        if latest_health.resting_hr and gen_health.resting_hr:
            if latest_health.resting_hr > gen_health.resting_hr + 10:
                return True

        # HRV dropped 20%+
        if latest_health.hrv and gen_health.hrv:
            if latest_health.hrv < gen_health.hrv * 0.8:
                return True

        # High stress
        if latest_health.stress_level and latest_health.stress_level > 70:
            return True

        return False

    def _parse_hr_zone(self, zone_str: str | None, athlete: Athlete) -> tuple[int | None, int | None]:
        """Parse HR zone string like 'Z3' or 'Z1-Z2'"""
        if not zone_str:
            return None, None
        max_hr = athlete.max_hr
        zones = {
            "Z1": (int(max_hr * 0.5), int(max_hr * 0.6)),
            "Z2": (int(max_hr * 0.6), int(max_hr * 0.7)),
            "Z3": (int(max_hr * 0.7), int(max_hr * 0.8)),
            "Z4": (int(max_hr * 0.8), int(max_hr * 0.9)),
            "Z5": (int(max_hr * 0.9), int(max_hr * 1.0)),
        }
        if "-" in zone_str:
            z1, z2 = zone_str.split("-")
            return zones[z1][0], zones[z2][1]
        return zones.get(zone_str, (None, None))

    def _map_hr_to_intensity(self, zone_str: str | None) -> IntensityZone:
        """Map HR zone to intensity zone"""
        if not zone_str:
            return IntensityZone.Z2
        if "Z1" in zone_str:
            return IntensityZone.Z1
        elif "Z4" in zone_str or "Z5" in zone_str:
            return IntensityZone.Z4
        elif "Z3" in zone_str:
            return IntensityZone.Z3
        return IntensityZone.Z2

        return False
