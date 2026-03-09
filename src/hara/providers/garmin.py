"""Garmin Connect provider."""

from datetime import date, datetime
from garminconnect import Garmin
import keyring
import os
from pathlib import Path
from hara.providers.base import WatchProvider
from hara.models import Activity, HealthStats, SleepData, ActivitySplit

# Set custom token directory
TOKEN_DIR = Path.home() / ".hara" / "garmin_tokens"
TOKEN_DIR.mkdir(parents=True, exist_ok=True)


class GarminProvider(WatchProvider):
    """Garmin Connect data provider."""

    SERVICE_NAME = "hara_garmin"

    def __init__(self):
        self.client: Garmin | None = None
        self._load_credentials()

    def _load_credentials(self):
        """Load saved credentials and login."""
        try:
            username = keyring.get_password(self.SERVICE_NAME, "username")
            if username:
                password = keyring.get_password(self.SERVICE_NAME, username)
                if password:
                    self.client = Garmin(username, password)
                    try:
                        # Try to load from tokenstore first
                        self.client.login(tokenstore=str(TOKEN_DIR))
                        print("DEBUG: Login successful from tokenstore")
                    except FileNotFoundError:
                        # Tokens don't exist, login with credentials
                        print("DEBUG: Tokens not found, logging in with credentials")
                        self.client.login()
                        # Save tokens for next time
                        self.client.garth.dump(str(TOKEN_DIR))
                        print(f"DEBUG: Tokens saved to {TOKEN_DIR}")
        except Exception as e:
            print(f"DEBUG: Load credentials failed: {e}")

    async def authenticate(self, username: str, password: str) -> bool:
        """Authenticate with Garmin Connect."""
        try:
            # Clear any existing token files for fresh authentication
            oauth1_token_file = TOKEN_DIR / "oauth1_token.json"
            oauth2_token_file = TOKEN_DIR / "oauth2_token.json"

            if oauth1_token_file.exists():
                oauth1_token_file.unlink()
            if oauth2_token_file.exists():
                oauth2_token_file.unlink()

            print("DEBUG: Starting fresh authentication")
            self.client = Garmin(username, password)
            # Login with credentials only (no tokenstore)
            self.client.login()

            # Save tokens after successful login
            self.client.garth.dump(str(TOKEN_DIR))
            print(f"DEBUG: Tokens saved to {TOKEN_DIR}")

            # Save credentials only after successful login
            keyring.set_password(self.SERVICE_NAME, "username", username)
            keyring.set_password(self.SERVICE_NAME, username, password)

            # Verify the client is properly authenticated
            if not self.client.garth.oauth1_token:
                print("DEBUG: OAuth1 token not found after login")
                return False

            return True
        except Exception as e:
            print(f"DEBUG: Authentication failed: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _calculate_tss(self, act: dict) -> int | None:
        """Calculate Training Stress Score."""
        duration_hours = act.get("duration", 0) / 3600
        avg_hr = act.get("averageHR")
        max_hr = act.get("maxHR")
        if not avg_hr or not max_hr:
            return None
        intensity_factor = avg_hr / max_hr
        return int(duration_hours * intensity_factor * 100)

    def _parse_hr_zones(self, act: dict) -> dict | None:
        """Parse heart rate zone distribution."""
        zones = act.get("timeInHeartRateZones")
        if not zones:
            return None
        return {
            "z1": zones.get("zone1Time", 0),
            "z2": zones.get("zone2Time", 0),
            "z3": zones.get("zone3Time", 0),
            "z4": zones.get("zone4Time", 0),
            "z5": zones.get("zone5Time", 0),
        }

    async def get_activities(self, start_date: date, end_date: date) -> list[Activity]:
        """Fetch activities from Garmin Connect."""
        if not self.client:
            print("DEBUG: client is None, not authenticated")
            return []

        print(f"DEBUG: Fetching activities from {start_date} to {end_date}")
        activities = []
        raw_activities = self.client.get_activities_by_date(
            start_date.isoformat(), end_date.isoformat()
        )

        print(f"DEBUG: Got {len(raw_activities)} total activities")
        for act in raw_activities:
            activity_type = act.get("activityType", {}).get("typeKey")
            if activity_type == "running":
                # Fetch detailed data
                details = self.client.get_activity(act["activityId"])
                summary = details.get("summaryDTO", {})

                # Convert Garmin RPE (0-100) to standard RPE (1-10)
                rpe = None
                if summary.get("directWorkoutRpe"):
                    rpe = max(1, min(10, int(summary["directWorkoutRpe"] / 10)))

                # Get heart rate zones
                hr_zones = None
                try:
                    hr_zones_data = self.client.get_activity_hr_in_timezones(act["activityId"])
                    if hr_zones_data:
                        hr_zones = {f"z{zone['zoneNumber']}": int(zone['secsInZone']) for zone in hr_zones_data}
                except Exception:
                    pass

                activities.append(Activity(
                    external_id=str(act["activityId"]),
                    date=datetime.fromisoformat(act["startTimeLocal"]).date(),
                    start_time=datetime.fromisoformat(act["startTimeLocal"]),
                    distance_meters=int(act.get("distance", 0)),
                    duration_seconds=int(act.get("duration", 0)),
                    avg_pace_mps=act.get("distance", 0) / max(act.get("duration", 1), 1),
                    avg_hr=act.get("averageHR"),
                    max_hr=act.get("maxHR"),
                    elevation_gain_meters=int(act.get("elevationGain", 0)),
                    rpe=rpe,
                    training_load_tss=int(summary["activityTrainingLoad"]) if summary.get("activityTrainingLoad") else None,
                    min_pace_mps=1000 / summary["maxSpeed"] if summary.get("maxSpeed") else None,
                    max_pace_mps=None,
                    hr_zone_distribution=hr_zones,
                    workout_type=details.get("eventTypeDTO", {}).get("typeKey"),
                    notes=details.get("description") or "",
                    cadence_avg=int(summary["averageRunCadence"]) if summary.get("averageRunCadence") else None,
                    recovery_hr=int(summary["recoveryHeartRate"]) if summary.get("recoveryHeartRate") else None,
                    aerobic_training_effect=summary.get("trainingEffect"),
                    anaerobic_training_effect=summary.get("anaerobicTrainingEffect"),
                    vertical_oscillation_cm=summary.get("verticalOscillation"),
                    stride_length_cm=int(summary["strideLength"]) if summary.get("strideLength") else None,
                    ground_contact_time_ms=int(summary["groundContactTime"]) if summary.get("groundContactTime") else None,
                ))

        print(f"DEBUG: Filtered {len(activities)} running activities")
        return activities

    async def get_activity_splits(self, activity_id: str) -> list[ActivitySplit]:
        """Fetch activity splits/laps."""
        if not self.client:
            return []

        try:
            splits_data = self.client.get_activity_splits(int(activity_id))
            splits = []
            for lap in splits_data.get('lapDTOs', []):
                if lap.get('distance') and lap.get('duration'):
                    splits.append(ActivitySplit(
                        activity_id=0,  # Will be set by caller
                        split_index=lap['lapIndex'],
                        distance_meters=int(lap['distance']),
                        duration_seconds=int(lap['duration']),
                        avg_pace_mps=lap['distance'] / max(lap['duration'], 1),
                        avg_hr=lap.get('averageHR'),
                        max_hr=lap.get('maxHR'),
                        elevation_gain_meters=int(lap.get('elevationGain', 0)),
                        cadence_avg=int(lap['averageRunCadence']) if lap.get('averageRunCadence') else None,
                    ))
            return splits
        except Exception as e:
            print(f"DEBUG: Failed to fetch splits for {activity_id}: {e}")
            return []

    async def get_health_stats(self, target_date: date) -> HealthStats | None:
        """Fetch health stats from Garmin Connect."""
        if not self.client:
            return None

        try:
            # Get basic stats
            stats = self.client.get_stats(target_date.isoformat())

            # Get HRV data separately
            hrv_value = None
            try:
                hrv_data = self.client.get_hrv_data(target_date.isoformat())
                hrv_summary = hrv_data.get("hrvSummary", {})
                hrv_value = hrv_summary.get("lastNightAvg")  # Use last night average HRV
            except Exception:
                pass  # HRV data might not be available

            return HealthStats(
                date=target_date,
                resting_hr=stats.get("restingHeartRate"),
                hrv=hrv_value,
                stress_level=stats.get("averageStressLevel"),
            )
        except Exception:
            return None

    async def get_sleep_data(self, target_date: date) -> SleepData | None:
        """Fetch sleep data from Garmin Connect."""
        if not self.client:
            return None

        try:
            sleep = self.client.get_sleep_data(target_date.isoformat())

            # Sleep data is nested in dailySleepDTO
            daily_sleep = sleep.get("dailySleepDTO", {})

            # Get sleep duration and stages
            sleep_time_seconds = daily_sleep.get("sleepTimeSeconds", 0)
            deep_sleep_seconds = daily_sleep.get("deepSleepSeconds", 0)

            # Get sleep quality score
            sleep_scores = daily_sleep.get("sleepScores", {})
            overall_score = sleep_scores.get("overall", {})
            quality_score = overall_score.get("value") if isinstance(overall_score, dict) else None

            return SleepData(
                date=target_date,
                duration_seconds=sleep_time_seconds,
                deep_sleep_seconds=deep_sleep_seconds,
                quality_score=quality_score,
            )
        except Exception as e:
            print(f"DEBUG: Failed to fetch sleep data for {target_date}: {e}")
            return None

    async def get_user_profile_data(self) -> dict | None:
        """Fetch user profile data including VO2 Max, height, weight."""
        if not self.client:
            return None

        try:
            profile = self.client.get_user_profile()
            user_data = profile.get("userData", {})

            # Convert grams to kg, cm stays as is
            weight_grams = user_data.get("weight")
            weight_kg = weight_grams / 1000 if weight_grams else None

            return {
                "vo2_max_running": user_data.get("vo2MaxRunning"),
                "lactate_threshold_hr": user_data.get("lactateThresholdHeartRate"),
                "height_cm": user_data.get("height"),
                "weight_kg": weight_kg,
            }
        except Exception as e:
            print(f"DEBUG: Failed to fetch user profile: {e}")
            return None

    async def upload_workout(self, workout) -> dict:
        """Upload workout plan to Garmin Connect."""
        if not self.client:
            raise Exception("Not authenticated")

        from garminconnect.workout import RunningWorkout, WorkoutSegment, ExecutableStep, StepType, ConditionType, TargetType

        garmin_steps = []
        for idx, step in enumerate(workout.steps):
            step_order = idx + 1

            # Determine step type
            if idx == 0:
                step_type_id, step_type_key = StepType.WARMUP, "warmup"
            elif idx == len(workout.steps) - 1:
                step_type_id, step_type_key = StepType.COOLDOWN, "cooldown"
            else:
                step_type_id, step_type_key = StepType.INTERVAL, "interval"

            # Build step with target values
            step_dict = {
                "stepOrder": step_order,
                "stepType": {"stepTypeId": step_type_id, "stepTypeKey": step_type_key, "displayOrder": step_type_id},
                "endCondition": {"conditionTypeId": ConditionType.TIME, "conditionTypeKey": "time", "displayOrder": 2, "displayable": True},
                "endConditionValue": float(step.duration_seconds)
            }

            # Add target type and values (prefer pace over HR for running)
            if step.target_pace_mps:
                speed = step.target_pace_mps
                step_dict["targetType"] = {
                    "workoutTargetTypeId": 6,
                    "workoutTargetTypeKey": "pace.zone",
                    "displayOrder": 6
                }
                step_dict["targetValueOne"] = speed * 1.05  # slower pace (lower speed)
                step_dict["targetValueTwo"] = speed * 0.95  # faster pace (higher speed)
            elif step.target_hr_min and step.target_hr_max:
                step_dict["targetType"] = {
                    "workoutTargetTypeId": TargetType.HEART_RATE,
                    "workoutTargetTypeKey": "heart.rate.zone",
                    "displayOrder": 2
                }
                step_dict["targetValueOne"] = float(step.target_hr_min)
                step_dict["targetValueTwo"] = float(step.target_hr_max)
            else:
                step_dict["targetType"] = {"workoutTargetTypeId": TargetType.NO_TARGET, "workoutTargetTypeKey": "no.target", "displayOrder": 1}

            garmin_steps.append(ExecutableStep(**step_dict))

        total_duration = sum(s.duration_seconds for s in workout.steps)

        workout_obj = RunningWorkout(
            workoutName=f"{workout.workout_type.value.title()} - {workout.date}",
            sportType={"sportTypeId": 1, "sportTypeKey": "running", "displayOrder": 1},
            estimatedDurationInSecs=total_duration,
            workoutSegments=[
                WorkoutSegment(
                    segmentOrder=1,
                    sportType={"sportTypeId": 1, "sportTypeKey": "running"},
                    workoutSteps=garmin_steps
                )
            ]
        )

        result = self.client.upload_running_workout(workout_obj)
        workout_id = result.get("workoutId")
        return {"workout_id": workout_id, "response": result}

    def schedule_workout(self, workout_id: int, date_str: str) -> dict:
        """Schedule a workout to calendar on specific date."""
        if not self.client:
            raise Exception("Not authenticated")

        url = f"{self.client.garmin_workouts_schedule_url}/{workout_id}"
        payload = {"date": date_str}
        return self.client.garth.post("connectapi", url, json=payload, api=True).json()
