# Hara

[中文](README_CN.md) | English

Hara is an AI-assisted running coach that turns race goals, Garmin activity
history, sleep, and daily health signals into adaptive training plans. It can
generate a single workout for today, a rolling 7-day plan, or a broader training
structure guided by VDOT-based pacing and periodization.

## What It Does

- **Goal-driven planning** for 5K, 10K, half marathon, and marathon targets
- **Adaptive daily workouts** based on recent activity, sleep, recovery, HR, HRV,
  and stress data
- **VDOT pace guidance** inspired by Jack Daniels' training methodology
- **Garmin Connect sync** for activities, splits, sleep, and health stats
- **Garmin workout upload** with calendar scheduling
- **FIT workout export** support through the built-in FIT tooling
- **Multiple LLM providers** via OpenAI-compatible and Anthropic Claude adapters
- **CLI-first workflow** with optional FastAPI routes for integration

## Requirements

- Python 3.12+
- PostgreSQL 15+
- Garmin Connect account, if you want automatic activity and health sync
- One LLM provider API key:
  - `OPENAI_API_KEY` for OpenAI-compatible APIs
  - `ANTHROPIC_API_KEY` for Claude

## Installation

```bash
git clone git@github.com:wooyoge/hara.git
cd hara
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Create a `.env` file in the repository root:

```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara

# Choose one provider.
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_BASE_URL=https://api.anthropic.com

# Or use OpenAI-compatible APIs.
# DEFAULT_LLM_PROVIDER=openai
# OPENAI_API_KEY=your_openai_api_key
# OPENAI_BASE_URL=https://api.openai.com/v1
```

Initialize the database:

```bash
hara init
```

`hara init` drops and recreates the application tables. Use it for first setup
or when you intentionally want a clean local database.

## Quick Start

The guided setup is the fastest path:

```bash
hara setup
```

It walks through database initialization, Garmin login, athlete profile creation,
race goal setup, and a 30-day data sync.

For manual setup:

```bash
hara init
hara connect garmin
hara athlete-create
hara goal-set
hara sync --days 30
hara plan today
```

## Daily Workflow

Generate or view today's workout:

```bash
hara plan today
```

Force regeneration when you want the latest health data to drive a new decision:

```bash
hara plan today --regenerate
```

Generate the next 7 days:

```bash
hara plan week
```

List saved workouts:

```bash
hara plan list
```

Upload today's workout to Garmin Connect and schedule it on the calendar:

```bash
hara workout-upload
```

Upload a specific date:

```bash
hara workout-upload --date 2026-05-01
```

Sync recent Garmin data after completing workouts:

```bash
hara sync --days 7
```

## Training Model

Hara combines rule-based running structure with LLM-assisted planning:

- **VDOT and pacing** estimate appropriate easy, threshold, interval, repetition,
  marathon, recovery, and long-run intensities.
- **Periodization** keeps the plan aligned with base, build, peak, and taper
  phases.
- **Daily adjustment** uses recent recovery signals and completed workouts to
  avoid blindly following a stale plan.
- **Rolling generation** prefers generating the workout you need now, so plans
  can respond to current data instead of locking in weeks of assumptions.

Supported workout methods include standard runs, hill repeats, fartlek,
progression runs, cruise intervals, Yasso 800s, tempo runs, track intervals, and
strides.

## Project Layout

```text
hara/
├── src/hara/
│   ├── ai/              # LLM adapters, schemas, and prompt templates
│   ├── api/             # FastAPI routes
│   ├── db/              # SQLAlchemy models and repositories
│   ├── fit/             # FIT reader, writer, and converter
│   ├── models/          # Domain models
│   ├── providers/       # Garmin and file-based data providers
│   ├── services/        # Planner, sync, and daily adjustment orchestration
│   ├── training/        # VDOT, pacing, zones, and periodization
│   ├── cli.py           # Typer CLI
│   └── main.py          # FastAPI app
├── alembic/             # Database migrations
├── alembic.ini
└── pyproject.toml
```

## API

Run the API server:

```bash
uvicorn hara.main:app --reload
```

Available route groups include athletes, goals, plans, and workouts. The health
check is available at:

```bash
curl http://127.0.0.1:8000/health
```

## Development

Install development dependencies:

```bash
pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

Create a migration:

```bash
alembic revision --autogenerate -m "describe change"
```

Apply migrations:

```bash
alembic upgrade head
```

## Troubleshooting

### Garmin Authentication

If login fails, first verify the same credentials in the Garmin Connect web app.
Some accounts may require a browser login or additional verification before CLI
access works.

### Missing Health Data

Run a longer sync window if daily plan generation has too little context:

```bash
hara sync --days 90
```

### Database Reset

Use this only when you want to discard local data:

```bash
hara init
```

### FIT or Garmin Upload Issues

Check that the generated workout exists for the target date, then retry upload:

```bash
hara plan today
hara workout-upload
```

## License

MIT License

## Acknowledgments

- Jack Daniels' Running Formula for the VDOT training framework
