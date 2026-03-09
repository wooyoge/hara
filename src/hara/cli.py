"""CLI application entry point."""

import typer
from datetime import date, timedelta
from pathlib import Path
from hara.db import Base, engine, SessionLocal
from hara.db.repositories import AthleteRepository, GoalRepository
from hara.models import Athlete, Goal, RaceType
from hara.services.planner import Planner
from hara.services.sync import SyncService
from hara.fit.writer import write_fit_workout

app = typer.Typer(name="hara", help="AI-driven running training plan generator")
plan_app = typer.Typer(help="Training plan commands")
app.add_typer(plan_app, name="plan")


def _show_next_step(message: str, command: str):
    """显示下一步提示"""
    typer.echo(f"\n💡 {message}: {typer.style(command, fg=typer.colors.CYAN, bold=True)}")


@app.command()
def init():
    """Initialize Hara system."""
    typer.echo("Initializing Hara...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    typer.echo("✅ Database initialized successfully!")
    _show_next_step("下一步", "hara connect")
    typer.echo(f"💡 或使用向导模式: {typer.style('hara setup', fg=typer.colors.GREEN, bold=True)}")


@app.command()
def connect(provider: str = "garmin"):
    """Connect to watch provider."""
    if provider != "garmin":
        typer.echo(f"❌ Provider {provider} not supported yet")
        raise typer.Exit(1)

    email = typer.prompt("Garmin email")
    password = typer.prompt("Garmin password", hide_input=True)

    from hara.providers.garmin import GarminProvider
    import asyncio

    garmin = GarminProvider()

    try:
        success = asyncio.run(garmin.authenticate(email, password))
        if success:
            typer.echo("✅ Connected to Garmin successfully!")
            _show_next_step("下一步", "hara athlete-create")
        else:
            typer.echo("❌ Authentication failed. Please check your credentials.")
            raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"❌ Failed to connect: {e}")
        raise typer.Exit(1)


@app.command()
def athlete_create():
    """Create athlete profile."""
    typer.echo("Creating athlete profile...")
    typer.echo("Fetching data from Garmin...")

    # Try to fetch data from Garmin
    from hara.providers.garmin import GarminProvider
    import asyncio

    provider = GarminProvider()
    garmin_data = asyncio.run(provider.get_user_profile_data())

    if garmin_data:
        typer.echo("✅ Garmin data fetched successfully")
        if garmin_data.get("vo2_max_running"):
            typer.echo(f"   VO2 Max: {garmin_data['vo2_max_running']}")
        if garmin_data.get("height_cm"):
            typer.echo(f"   Height: {garmin_data['height_cm']} cm")
        if garmin_data.get("weight_kg"):
            typer.echo(f"   Weight: {garmin_data['weight_kg']} kg")
    else:
        typer.echo("⚠️  Could not fetch Garmin data, please enter manually")
        garmin_data = {}

    typer.echo("\nPlease enter athlete information:")

    name = typer.prompt("Name")
    birth_date_str = typer.prompt("Birth date (YYYY-MM-DD)")

    # Height (with Garmin default if available)
    height_default = garmin_data.get("height_cm")
    if height_default:
        height_prompt = f"Height (cm) [default: {height_default}]"
        height_input = typer.prompt(height_prompt, default=str(height_default))
    else:
        height_input = typer.prompt("Height (cm)")
    height_cm = float(height_input)

    # Weight (with Garmin default if available)
    weight_default = garmin_data.get("weight_kg")
    if weight_default:
        weight_prompt = f"Weight (kg) [default: {weight_default:.1f}]"
        weight_input = typer.prompt(weight_prompt, default=f"{weight_default:.1f}")
    else:
        weight_input = typer.prompt("Weight (kg)")
    weight_kg = float(weight_input)

    # Max HR (required, suggest lactate threshold HR if available)
    lactate_hr = garmin_data.get("lactate_threshold_hr")
    if lactate_hr:
        typer.echo(f"💡 Tip: Your lactate threshold HR is {lactate_hr}, max HR is typically 10-20 bpm higher")
    max_hr = int(typer.prompt("Max heart rate (required)"))

    # Optional fields
    resting_hr_input = typer.prompt("Resting heart rate (optional, press Enter to skip)", default="", show_default=False)
    resting_hr = int(resting_hr_input) if resting_hr_input else None

    # VO2 Max from Garmin
    vo2_max = garmin_data.get("vo2_max_running")
    if vo2_max:
        typer.echo(f"   VO2 Max: {vo2_max}")

    # VDOT (optional, can be calculated later from race performance)
    vdot_input = typer.prompt("Current VDOT (optional, press Enter to skip or calculate from race)", default="", show_default=False)
    current_vdot = float(vdot_input) if vdot_input else None

    # Language preference
    typer.echo("\nLanguage preference:")
    typer.echo("  1. English (en)")
    typer.echo("  2. 中文 (zh)")
    lang_choice = typer.prompt("Select language (1-2)", type=int, default=1)
    language = "zh" if lang_choice == 2 else "en"

    from datetime import datetime
    birth_date = datetime.strptime(birth_date_str, "%Y-%m-%d").date()

    db = SessionLocal()
    try:
        athlete_repo = AthleteRepository(db)
        athlete = Athlete(
            name=name,
            birth_date=birth_date,
            height_cm=height_cm,
            weight_kg=weight_kg,
            max_hr=max_hr,
            resting_hr=resting_hr,
            vo2_max=vo2_max,
            current_vdot=current_vdot,
            language=language
        )
        created = athlete_repo.create(athlete)
        typer.echo(f"\n✅ Athlete created: {created.name} (ID: {created.id})")
        typer.echo(f"   Height: {created.height_cm} cm")
        typer.echo(f"   Weight: {created.weight_kg} kg")
        typer.echo(f"   Max HR: {created.max_hr} bpm")
        if created.vo2_max:
            typer.echo(f"   VO2 Max: {created.vo2_max}")
        if created.current_vdot:
            typer.echo(f"   VDOT: {created.current_vdot}")
        _show_next_step("下一步", "hara goal-set")
    except Exception as e:
        typer.echo(f"❌ Failed to create athlete: {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
    finally:
        db.close()


@app.command()
def goal_set():
    """Set a race goal."""
    typer.echo("Setting race goal...")

    db = SessionLocal()
    try:
        athlete_repo = AthleteRepository(db)
        athletes = athlete_repo.list()

        if not athletes:
            typer.echo("❌ No athlete found. Please create one first with: hara athlete-create")
            raise typer.Exit(1)

        athlete = athletes[0]
        typer.echo(f"Setting goal for {athlete.name}\n")

        # Select race type
        typer.echo("Race type:")
        typer.echo("  1. 5K")
        typer.echo("  2. 10K")
        typer.echo("  3. Half Marathon")
        typer.echo("  4. Marathon")
        race_choice = typer.prompt("Select race type (1-4)", type=int)

        race_type_map = {
            1: RaceType.FIVE_K,
            2: RaceType.TEN_K,
            3: RaceType.HALF_MARATHON,
            4: RaceType.MARATHON
        }

        if race_choice not in race_type_map:
            typer.echo("❌ Invalid choice")
            raise typer.Exit(1)

        race_type = race_type_map[race_choice]

        # Get target time
        typer.echo(f"\nTarget time for {race_type.value}:")
        hours = typer.prompt("Hours", type=int, default=0)
        minutes = typer.prompt("Minutes", type=int)
        seconds = typer.prompt("Seconds", type=int, default=0)
        target_time_seconds = hours * 3600 + minutes * 60 + seconds

        # Get race date
        race_date_str = typer.prompt("Race date (YYYY-MM-DD)")
        from datetime import datetime
        race_date = datetime.strptime(race_date_str, "%Y-%m-%d").date()

        # Calculate weeks to race
        from datetime import date as date_class
        today = date_class.today()
        days_to_race = (race_date - today).days
        weeks_to_race = max(1, days_to_race // 7)

        if days_to_race < 0:
            typer.echo("❌ Race date must be in the future")
            raise typer.Exit(1)

        typer.echo(f"\n📅 Weeks to race: {weeks_to_race}")

        # Calculate target VDOT
        from hara.training.vdot import calculate_vdot_from_race
        target_vdot = calculate_vdot_from_race(race_type, target_time_seconds)
        typer.echo(f"🎯 Target VDOT: {target_vdot:.1f}")

        # Create goal
        goal_repo = GoalRepository(db)
        goal = Goal(
            athlete_id=athlete.id,
            race_type=race_type,
            target_time_seconds=target_time_seconds,
            race_date=race_date,
            weeks_to_race=weeks_to_race,
            target_vdot=target_vdot
        )
        created = goal_repo.create(goal)

        typer.echo(f"\n✅ Goal created successfully!")
        typer.echo(f"   Race: {created.race_type.value}")
        typer.echo(f"   Target: {hours:02d}:{minutes:02d}:{seconds:02d}")
        typer.echo(f"   Date: {created.race_date}")
        typer.echo(f"   VDOT: {created.target_vdot:.1f}")
        _show_next_step("下一步", "hara sync")
        typer.echo(f"   然后运行 {typer.style('hara plan today', fg=typer.colors.CYAN, bold=True)} 查看训练计划")

    except Exception as e:
        typer.echo(f"❌ Failed to create goal: {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
    finally:
        db.close()


@app.command()
def sync(days: int = 7):
    """Sync watch data."""
    db = SessionLocal()
    try:
        from hara.providers.garmin import GarminProvider
        from hara.db.repositories import ActivityRepository, HealthStatsRepository, SleepDataRepository, ActivitySplitRepository
        import asyncio

        athlete_repo = AthleteRepository(db)
        athletes = athlete_repo.list()

        if not athletes:
            typer.echo("❌ No athlete found. Please create one first with: hara athlete-create")
            raise typer.Exit(1)

        athlete = athletes[0]
        typer.echo(f"Syncing data for {athlete.name}...")
        typer.echo(f"Fetching last {days} days...")

        provider = GarminProvider()
        activity_repo = ActivityRepository(db)
        health_repo = HealthStatsRepository(db)
        sleep_repo = SleepDataRepository(db)
        split_repo = ActivitySplitRepository(db)

        service = SyncService(provider, activity_repo, health_repo, sleep_repo, split_repo)

        result = asyncio.run(service.sync_all(athlete.id, days))

        typer.echo(f"✅ Sync completed:")
        typer.echo(f"   - Activities: {result['activities']}")
        typer.echo(f"   - Splits: {result['splits']}")
        typer.echo(f"   - Health stats: {result['health_stats']}")
        typer.echo(f"   - Sleep data: {result['sleep_data']}")
        typer.echo(f"   - Health stats: {result['health_stats']}")
        typer.echo(f"   - Sleep data: {result['sleep_data']}")
        _show_next_step("查看训练计划", "hara plan today")
    except Exception as e:
        typer.echo(f"❌ Sync failed: {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
    finally:
        db.close()


@plan_app.command("today")
def plan_today(regenerate: bool = typer.Option(False, "--regenerate", help="Force regenerate")):
    """Show today's workout (generates if not exists)."""
    import asyncio
    import logging
    from datetime import date
    logging.basicConfig(level=logging.INFO)

    db = SessionLocal()
    try:
        from hara.db.repositories import (
            DailyWorkoutRepository, AthleteRepository, GoalRepository,
            ActivityRepository, HealthStatsRepository, SleepDataRepository,
            TrainingPlanRepository, ActivitySplitRepository
        )

        athlete_repo = AthleteRepository(db)
        athletes = athlete_repo.list()
        if not athletes:
            typer.echo("❌ No athlete found")
            raise typer.Exit(1)

        athlete = athletes[0]

        # Always sync today's data
        health_repo = HealthStatsRepository(db)
        typer.echo("🔄 Syncing today's health data...")
        from hara.providers.garmin import GarminProvider
        from hara.services.sync import SyncService

        provider = GarminProvider()
        sync_service = SyncService(
            provider,
            ActivityRepository(db),
            health_repo,
            SleepDataRepository(db),
            ActivitySplitRepository(db)
        )
        result = asyncio.run(sync_service.sync_all(athlete.id, days=1))
        typer.echo(f"✅ Synced: {result['health_stats']} health records")
        typer.echo("ℹ️  已自动同步今日健康数据")

        workout_repo = DailyWorkoutRepository(db)
        planner = Planner(
            GoalRepository(db),
            TrainingPlanRepository(db),
            workout_repo,
            athlete_repo,
            ActivityRepository(db),
            health_repo,
            SleepDataRepository(db),
        )

        if regenerate:
            typer.echo("🔄 Regenerating today's workout...")
            existing = workout_repo.get_by_athlete_date(athlete.id, date.today())
            if existing:
                from hara.db.models import DailyWorkoutORM
                db.query(DailyWorkoutORM).filter(DailyWorkoutORM.id == existing.id).delete()
                db.commit()

        typer.echo("🤔 AI 正在生成训练计划...")
        workout = asyncio.run(planner.generate_today(athlete.id))
        typer.echo("✅ 计划生成完成\n")

        typer.echo(f"📅 {workout.date}")
        typer.echo(f"类型: {workout.workout_type.value}")
        if workout.workout_method:
            typer.echo(f"方式: {workout.workout_method.value}")
        typer.echo(f"总距离: {workout.total_distance_meters/1000:.1f}km")

        if len(workout.steps) > 1:
            typer.echo(f"\n📋 训练结构 ({len(workout.steps)} 个阶段):")
            for i, step in enumerate(workout.steps, 1):
                if step.target_pace_mps:
                    pace_min = int(1000 / step.target_pace_mps / 60)
                    pace_sec = int((1000 / step.target_pace_mps) % 60)
                    pace_str = f"{pace_min}:{pace_sec:02d}/km"
                else:
                    pace_str = "恢复"
                hr_str = f"HR {step.target_hr_min}-{step.target_hr_max}" if step.target_hr_min else ""
                typer.echo(f"  {i}. {step.description} - {pace_str} {hr_str}")
        else:
            typer.echo(f"\n📝 {workout.notes}")

        if "⚠️" in workout.notes:
            if typer.confirm("\nRegenerate with current health data?", default=False):
                workout = asyncio.run(planner.generate_today(athlete.id))
                typer.echo(f"\n✅ Regenerated")
                typer.echo(f"Type: {workout.workout_type.value}")
                typer.echo(f"Distance: {workout.total_distance_meters/1000:.1f}km")

        typer.echo(f"\n💡 提示:")
        typer.echo(f"   - 上传到手表: {typer.style('hara workout-upload', fg=typer.colors.GREEN, bold=True)}")
        typer.echo(f"   - 完成后同步: {typer.style('hara sync', fg=typer.colors.CYAN, bold=True)}")
    except Exception as e:
        typer.echo(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
    finally:
        db.close()


@plan_app.command("list")
def plan_list():
    """List all workouts in the plan."""
    db = SessionLocal()
    try:
        from hara.db.repositories import DailyWorkoutRepository
        workout_repo = DailyWorkoutRepository(db)
        workouts = workout_repo.list()
        if not workouts:
            typer.echo("No workouts found")
            return
        for workout in workouts:
            status = "✅" if workout.completed else "⏳"
            typer.echo(f"{status} {workout.date} - {workout.workout_type.value} - {workout.total_distance_meters/1000:.1f}km")
    finally:
        db.close()


@plan_app.command("week")
def plan_week():
    """Show this week's plan (7 days from today)."""
    import asyncio
    import logging
    from datetime import date
    logging.basicConfig(level=logging.INFO)

    db = SessionLocal()
    try:
        from hara.db.repositories import (
            DailyWorkoutRepository, AthleteRepository, GoalRepository,
            ActivityRepository, HealthStatsRepository, SleepDataRepository,
            TrainingPlanRepository
        )

        athlete_repo = AthleteRepository(db)
        athletes = athlete_repo.list()
        if not athletes:
            typer.echo("❌ No athlete found")
            raise typer.Exit(1)

        athlete = athletes[0]

        # Two-layer health data check
        health_repo = HealthStatsRepository(db)

        # Layer 1: Check if any historical data exists
        latest_health = health_repo.get_latest(athlete.id)
        if not latest_health:
            typer.echo("⚠️  No health data found. Syncing last 90 days...")
            from hara.providers.garmin import GarminProvider
            from hara.services.sync import SyncService

            provider = GarminProvider()
            sync_service = SyncService(
                provider,
                ActivityRepository(db),
                health_repo,
                SleepDataRepository(db)
            )
            result = asyncio.run(sync_service.sync_all(athlete.id, days=90))
            typer.echo(f"✅ Synced: {result['health_stats']} health records")
            typer.echo("ℹ️  已自动同步健康数据")

        # Layer 2: Check if today's data exists
        today_health = health_repo.get_by_date(athlete.id, date.today())
        if not today_health:
            typer.echo("⚠️  No health data for today. Syncing...")
            from hara.providers.garmin import GarminProvider
            from hara.services.sync import SyncService

            provider = GarminProvider()
            sync_service = SyncService(
                provider,
                ActivityRepository(db),
                health_repo,
                SleepDataRepository(db)
            )
            result = asyncio.run(sync_service.sync_all(athlete.id, days=1))
            typer.echo(f"✅ Synced: {result['health_stats']} health records")
            typer.echo("ℹ️  已自动同步健康数据")

        planner = Planner(
            GoalRepository(db),
            TrainingPlanRepository(db),
            DailyWorkoutRepository(db),
            athlete_repo,
            ActivityRepository(db),
            health_repo,
            SleepDataRepository(db),
        )

        typer.echo("📅 Generating this week's plan...")
        workouts = asyncio.run(planner.generate_week(athlete.id))

        typer.echo(f"\nThis week ({workouts[0].date} - {workouts[-1].date}):\n")
        for workout in workouts:
            day_name = workout.date.strftime("%a")
            typer.echo(f"{day_name} {workout.date}: {workout.workout_type.value} {workout.total_distance_meters/1000:.1f}km")
        _show_next_step("查看今日详细训练", "hara plan today")
    except Exception as e:
        typer.echo(f"❌ Failed: {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)
    finally:
        db.close()


@app.command()
def workout_upload(
    date_str: str = typer.Option(None, "--date", help="Date (YYYY-MM-DD), default today")
):
    """Upload and schedule workout to Garmin Connect."""
    from datetime import datetime, date as date_class
    import asyncio

    db = SessionLocal()
    try:
        workout_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date_class.today()

        athlete_repo = AthleteRepository(db)
        athletes = athlete_repo.list()
        if not athletes:
            typer.echo("❌ No athlete found")
            raise typer.Exit(1)

        from hara.db.repositories import DailyWorkoutRepository
        workout_repo = DailyWorkoutRepository(db)
        workout = workout_repo.get_by_athlete_date(athletes[0].id, workout_date)

        if not workout:
            typer.echo(f"❌ No workout found for {workout_date}")
            typer.echo(f"💡 Run 'hara plan today' to generate")
            raise typer.Exit(1)

        typer.echo(f"📤 Uploading to Garmin Connect...")
        from hara.providers.garmin import GarminProvider
        provider = GarminProvider()
        result = asyncio.run(provider.upload_workout(workout))
        workout_id = result["workout_id"]

        typer.echo(f"📅 Scheduling to calendar for {workout_date}...")
        provider.schedule_workout(workout_id, workout_date.strftime("%Y-%m-%d"))

        typer.echo(f"✅ Uploaded and scheduled: {workout.workout_type.value} - {workout.total_distance_meters/1000:.1f}km")
    except Exception as e:
        typer.echo(f"❌ Failed: {e}")
        raise typer.Exit(1)
    finally:
        db.close()


@app.command()
def setup():
    """🚀 向导式初始化 - 按步骤完成所有设置"""
    typer.echo("🚀 欢迎使用 Hara 训练计划系统\n")
    typer.echo("本向导将引导你完成以下步骤：")
    typer.echo("  1️⃣  初始化数据库")
    typer.echo("  2️⃣  连接 Garmin 账户")
    typer.echo("  3️⃣  创建运动员档案")
    typer.echo("  4️⃣  设置比赛目标")
    typer.echo("  5️⃣  同步历史数据（近30天）\n")

    if not typer.confirm("开始设置？", default=True):
        raise typer.Exit()

    # Step 1: Init
    typer.echo("\n" + "="*50)
    typer.echo("步骤 1/5: 初始化数据库")
    typer.echo("="*50)
    init()

    # Step 2: Connect
    typer.echo("\n" + "="*50)
    typer.echo("步骤 2/5: 连接 Garmin")
    typer.echo("="*50)
    connect()

    # Step 3: Athlete Create
    typer.echo("\n" + "="*50)
    typer.echo("步骤 3/5: 创建运动员档案")
    typer.echo("="*50)
    athlete_create()

    # Step 4: Goal Set
    typer.echo("\n" + "="*50)
    typer.echo("步骤 4/5: 设置比赛目标")
    typer.echo("="*50)
    goal_set()

    # Step 5: Sync historical data
    typer.echo("\n" + "="*50)
    typer.echo("步骤 5/5: 同步历史数据")
    typer.echo("="*50)
    typer.echo("正在同步近30天的训练和健康数据...")
    sync(days=30)

    # Ask user preference
    typer.echo("\n" + "="*50)
    typer.echo("🎉 设置完成！")
    typer.echo("="*50)
    typer.echo("\n你想查看：")
    typer.echo("  1. 今日训练计划 (hara plan today)")
    typer.echo("  2. 本周训练计划 (hara plan week)")

    choice = typer.prompt("请选择 (1-2)", type=int, default=1)

    typer.echo("\n" + "="*50)
    if choice == 2:
        typer.echo("正在生成本周训练计划...")
        typer.echo("="*50)
        plan_week()
    else:
        typer.echo("正在生成今日训练计划...")
        typer.echo("="*50)
        plan_today()


if __name__ == "__main__":
    app()
