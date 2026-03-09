# Hara

[中文](README_CN.md) | English

An AI-driven personalized running training plan generator that creates adaptive training plans based on your race goals and daily fitness data.

## Features

- 🎯 **Goal-Oriented Planning**: Set your race goal (5K, 10K, Half Marathon, Marathon) and target time
- 🤖 **AI-Powered**: Supports multiple AI providers (Claude, ChatGPT) to generate scientifically-based training plans
- 📊 **VDOT-Based**: Training zones calculated using Jack Daniels' VDOT methodology
- ⌚ **Garmin Integration**: Syncs activities, sleep, and health data from Garmin Connect
- 📱 **FIT File Export**: Generates workout files that can be imported to Garmin devices
- 🔄 **Adaptive Training**: Adjusts daily workouts based on fatigue and recovery status
- 📈 **Periodization**: Implements proper base/build/peak/taper phases
- ⚡ **Rolling Generation**: Generate today's workout or this week's plan on-demand (fast, flexible)
- 📅 **Garmin Calendar Sync**: Automatically schedules workouts to Garmin Connect calendar

## Installation

### Prerequisites

- Python 3.12 or higher
- PostgreSQL 15+
- Garmin Connect account (for activity sync)
- OpenAI API key

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/hara.git
cd hara
```

2. Install dependencies:
```bash
pip install -e .
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables (choose one AI provider):

**Option A: OpenAI**
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara
DEFAULT_LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
```

**Option B: Claude**
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

4. Initialize database:
```bash
hara init
```

## Quick Start

### Option A: Quick Setup (Recommended)
```bash
hara setup
```
This interactive command will guide you through:
- Database initialization
- Garmin connection (optional)
- Athlete profile creation
- Race goal setting

### Option B: Step-by-Step Setup

### 1. Initialize Database
```bash
hara init
```

### 2. Connect to Garmin (Optional)
```bash
hara connect garmin
```

### 3. Create Athlete Profile
```bash
hara athlete-create
```
This will fetch data from Garmin if connected, or prompt for manual entry.

### 4. Set Race Goal
```bash
hara goal-set
```
Choose your race type (5K/10K/Half/Marathon), target time, and race date.

### 5. Sync Activities (Optional)
```bash
hara sync --days 30
```

### 6. Generate Training Plan

**Rolling Generation (Recommended)**
```bash
# Generate today's workout (fast, ~5-10s)
hara plan today

# Generate this week's plan (7 days)
hara plan week
```

### 7. View Your Plan
```bash
# View today's workout (auto-generates if not exists)
hara plan today

# Force regenerate today's workout
hara plan today --regenerate

# View this week's plan
hara plan week

# View all workouts
hara plan list
```

### 8. Upload Workout to Garmin Calendar
```bash
hara workout-upload
```

## Architecture

```
hara/
├── src/hara/
│   ├── models/          # Pydantic data models
│   ├── db/              # SQLAlchemy ORM & repositories
│   ├── training/        # VDOT, pacing, periodization
│   ├── providers/       # Garmin Connect integration
│   ├── ai/              # LLM adapters & prompt templates
│   ├── fit/             # FIT file reader/writer
│   ├── services/        # Business logic orchestration
│   ├── api/             # FastAPI routes
│   └── cli.py           # Typer CLI commands
├── alembic/             # Database migrations
└── tests/               # Unit tests
```

## Training Science

Hara uses the **VDOT system** developed by Jack Daniels to calculate training paces:

### Workout Types (Intensity Levels)

- **Easy (E)**: Recovery and base building
- **Long (L)**: Extended easy runs for endurance
- **Recovery**: Very easy, active recovery
- **Marathon (M)**: Race pace for marathon
- **Threshold (T)**: Lactate threshold training
- **Interval (I)**: VO2max development
- **Repetition (R)**: Speed and running economy
- **Rest**: Complete rest day

### Workout Methods (Training Techniques)

Hara can vary training methods to prevent monotony and target different adaptations:

- **Standard**: Regular execution
- **Hill Repeats**: Uphill efforts for strength and power
- **Fartlek**: Unstructured speed play
- **Progression**: Start easy, gradually increase pace
- **Cruise Intervals**: Threshold intervals with short recovery
- **Yasso 800s**: 10 × 800m at target pace
- **Tempo Run**: Sustained threshold run
- **Track Intervals**: Track-based interval training
- **Strides**: Short acceleration bursts (100m pickups)

Training plans follow **periodization principles**:
- **Base Phase**: Build aerobic foundation (40-50% of plan)
- **Build Phase**: Increase intensity (25-30%)
- **Peak Phase**: Race-specific workouts (15-20%)
- **Taper Phase**: Recovery before race (10-15%)

### Rolling Generation

Hara supports two generation modes:

**Rolling Generation** (Recommended):
- Generate today's workout or this week's plan on-demand
- Fast response (~5-10s for today, ~15-20s for week)
- Adapts to current health data (HR, HRV, stress)
- Smart caching: returns existing workout unless health changes significantly
- Long-term goal still guides training progression

**Full Plan Generation**:
- Generate complete N-week plan upfront
- Slower (~30s-2min depending on plan length)
- May timeout for very long plans (>12 weeks)
- Useful for viewing overall structure

## API Usage

Start the API server:
```bash
uvicorn hara.main:app --reload
```

### Endpoints

- `GET /health` - Health check
- `POST /api/athletes` - Create athlete
- `GET /api/athletes/{id}` - Get athlete
- `POST /api/goals` - Create goal
- `GET /api/workouts/today` - Get today's workout
- `POST /api/workouts/export` - Export workout to FIT

## Development

### Run Tests

```bash
pytest
```

### Database Migrations

Create a new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

## Configuration

### AI Models

Hara supports multiple LLM providers:

**OpenAI** (default):
```env
DEFAULT_LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.openai.com/v1
```

**Anthropic Claude**:
```env
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_key
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

## Troubleshooting

### Garmin Connection Issues

If authentication fails:
1. Check credentials are correct
2. Try logging in via web browser first
3. Check if Garmin Connect is accessible

### FIT File Import Issues

If Garmin device doesn't recognize FIT files:
1. Verify file size > 0 bytes
2. Check file extension is `.fit`
3. Try importing via Garmin Connect web interface first

### Database Reset

If you encounter duplicate data or want to start fresh:
```bash
hara init
```
This will drop all existing data and recreate tables.

## License

MIT License

## Acknowledgments

- Jack Daniels' Running Formula for VDOT methodology
