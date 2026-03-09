# Hara - AI 运动训练计划生成器

> 基于运动手表数据 + AI 的个性化跑步训练计划生成系统

## 1. 项目背景

### 1.1 解决的问题

跑者在备赛时需要科学的训练计划，但：
- 通用模板无法适配个人体能和恢复状态
- 专业教练成本高，且难以每天根据数据调整
- 手表内置的训练建议（如 Garmin Coach、COROS Coach）灵活性有限

### 1.2 目标

构建一个系统，用户设定比赛目标（如「12周后全马跑进 3:30」），系统：
1. 从佳明/高驰手表拉取近期活动、健康、睡眠数据
2. 通过 AI 模型生成个性化的周期化训练计划
3. 每天根据前一天数据（睡眠质量、训练完成情况、疲劳度）动态调整
4. 输出文字训练方案 + FIT Workout 文件（可直接导入手表执行）

### 1.3 产品形态

- **初期**：CLI 命令行工具 + REST API 服务
- **后期**：可接入 Web/App 前端

---

## 2. 技术决策

| 维度 | 选择 | 理由 |
|------|------|------|
| 语言 | Python 3.12+ | AI SDK 生态最成熟，FIT 文件处理库丰富 |
| Web 框架 | FastAPI | 异步性能优秀，OpenAPI 自动文档 |
| CLI 框架 | Typer | 基于类型提示，与 FastAPI 风格一致 |
| 数据库 | PostgreSQL | 生产级关系型数据库，JSON 支持好 |
| ORM | SQLAlchemy 2.0 (async) | Python 标准 ORM，async 支持 |
| 迁移 | Alembic | SQLAlchemy 配套迁移工具 |
| AI 模型 | 多模型可切换 | Claude (Anthropic) + OpenAI GPT，通过 adapter 抽象 |
| AI 输出 | JSON Schema 结构化输出 | 保证输出可解析、可验证 |
| 佳明数据 | python-garminconnect (初期) | 非官方库，100+端点，快速可用 |
| 佳明数据(后期) | Garmin Connect Developer API | 官方 OAuth 2.0 PKCE |
| 高驰数据 | FIT 文件上传 (初期) | 高驰无公开 API |
| 高驰数据(后期) | Terra API / 官方合作 | 聚合平台或合作伙伴 API |
| FIT 处理 | garmin-fit-sdk | Garmin 官方 Python SDK |
| 训练方法论 | VDOT + 80/20 + 周期化 | 业界标准，有科学依据 |
| 包管理 | uv | 快速的 Python 包管理器 |

---

## 3. 系统架构

### 3.1 整体分层

```
┌─────────────────────────────────────────────────────┐
│                    CLI / API Layer                    │
│              FastAPI + Typer (CLI)                    │
├─────────────────────────────────────────────────────┤
│                  Service Layer                       │
│  ┌──────────┐  ┌──────────┐  ┌────────────────┐    │
│  │ Training  │  │  Athlete │  │   Workout      │    │
│  │ Planner   │  │  Profile │  │   Generator    │    │
│  └────┬─────┘  └────┬─────┘  └───────┬────────┘    │
├───────┼──────────────┼────────────────┼─────────────┤
│       │         Core Domain           │              │
│  ┌────┴─────┐  ┌────┴─────┐  ┌──────┴───────┐     │
│  │ AI Engine│  │  Watch    │  │  FIT Builder │     │
│  │(multi-LLM│  │  Provider │  │  (encode/    │     │
│  │ adapter) │  │  (abstract│  │   decode)    │     │
│  └────┬─────┘  └────┬─────┘  └──────────────┘     │
├───────┼──────────────┼──────────────────────────────┤
│       │        Infrastructure                        │
│  ┌────┴─────┐  ┌────┴──────────────────────┐       │
│  │Claude/GPT│  │ Garmin │ COROS  │ FIT File │       │
│  │  APIs    │  │Provider│Provider│ Provider │       │
│  └──────────┘  └────────┴────────┴──────────┘       │
├─────────────────────────────────────────────────────┤
│                   PostgreSQL                         │
└─────────────────────────────────────────────────────┘
```

### 3.2 核心流程

```
用户设定比赛目标 (如: 12周后全马 3:30)
        │
        ▼
┌─ 确定性计算 (代码) ────────────────────┐
│  1. VDOT 计算 (比赛成绩 → VDOT 值)     │
│  2. 配速区间 (VDOT → E/M/T/I/R 配速)   │
│  3. 周期化规划 (倒推 base/build/peak/   │
│     taper 周数和每周跑量)               │
└────────────────────┬───────────────────┘
                     │
                     ▼
┌─ 数据采集 ─────────────────────────────┐
│  4. 同步手表数据                        │
│     - 近4周活动 (配速/心率/距离趋势)     │
│     - 体能指标 (VO2Max/训练负荷/状态)    │
│     - 健康指标 (HRV/静息心率/压力)       │
│     - 前一天睡眠 (时长/质量/深睡比例)    │
└────────────────────┬───────────────────┘
                     │
                     ▼
┌─ AI 个性化 (LLM) ──────────────────────┐
│  5. 构建 Prompt                         │
│     System: 运动科学知识库               │
│     Context: 配速区间 + 手表数据摘要     │
│     Task: 生成未来7天具体训练安排        │
│  6. LLM 结构化输出 (JSON Schema)        │
│  7. Pydantic 验证 + 业务逻辑校验        │
└────────────────────┬───────────────────┘
                     │
                     ▼
┌─ 输出 ─────────────────────────────────┐
│  8. 文字训练方案 (CLI/API 展示)         │
│  9. FIT Workout 文件 (导入手表执行)     │
│  10. 存储到数据库 (历史记录追踪)        │
└────────────────────────────────────────┘
```

### 3.3 每日调整流程

```
每天早上:
  1. 自动同步前一天数据 (活动完成情况 + 睡眠 + 健康)
  2. 对比计划 vs 实际:
     - 计划10km easy, 实际跑了8km → AI考虑是否补量
     - 睡眠质量差, HRV偏低 → AI建议降低强度
     - 训练负荷过高 → AI建议恢复日
  3. AI 调整今天的训练安排
  4. 输出调整后的方案
```

**幂等性保证:**
- 同步操作以 `(athlete_id, date, provider, activity_id)` 为幂等键，重复执行自动 upsert
- 每日调整以 `(athlete_id, date)` 为键，同一天多次调用覆盖上一次结果
- WorkoutCompletion 以 `(workout_id, activity_id)` 去重

**异常处理:**
- Provider API 超时/限流 → 指数退避重试（最多 3 次），失败后跳过本次同步，不影响已有数据
- LLM 调用失败 → 保留原计划不调整，提示用户

---

## 4. 数据模型

### 4.1 运动员档案 (Athlete)

```python
class Athlete:
    id: UUID
    name: str
    email: str

    # 生理指标
    max_heart_rate: int             # 最大心率 (bpm)
    resting_heart_rate: int         # 静息心率 (bpm)
    vdot: float                     # 当前 VDOT 值 (根据最佳比赛成绩计算)
    threshold_pace: str             # 乳酸阈配速 (如 "5:00" min/km)

    # 心率区间 (5区)
    heart_rate_zones: list[tuple[int, int]]  # [(zone1_low, zone1_high), ...]

    # 手表信息
    watch_provider: Literal["garmin", "coros"]
    # 凭据不入库，见 §6.4 凭据管理策略

    # 滚动基线 (每次同步数据时自动更新)
    baseline_hrv_7d: float | None          # 7天HRV均值 (ms)
    baseline_rhr_7d: float | None          # 7天静息心率均值 (bpm)
    baseline_sleep_score_7d: float | None  # 7天睡眠评分均值 (0-100)
    baseline_updated_at: datetime | None

    # 训练偏好
    preferred_days_per_week: int    # 每周训练天数 (3-7)
    long_run_day: str               # 长距离日 (默认周末)

    created_at: datetime
    updated_at: datetime
```

### 4.2 比赛目标 (RaceGoal)

```python
class RaceGoal:
    id: UUID
    athlete_id: UUID

    race_type: Literal["5K", "10K", "HM", "FM", "Ultra"]
    race_name: str                  # 赛事名称 (如 "2026北京马拉松")
    target_time: timedelta          # 目标完赛时间 (如 3:30:00)
    race_date: date                 # 比赛日期
    priority: Literal["A", "B", "C"]  # A=主赛 B=备赛 C=训练赛

    # 由系统计算填充
    target_vdot: float              # 目标成绩对应的 VDOT
    weeks_until_race: int           # 距离比赛的周数

    status: Literal["active", "completed", "cancelled"]
    created_at: datetime
```

### 4.3 训练计划 (TrainingPlan)

```python
class TrainingPlan:
    id: UUID
    athlete_id: UUID
    goal_id: UUID

    methodology: Literal["daniels", "80_20", "polarized"]
    start_date: date
    end_date: date
    total_weeks: int

    # 计算得出的配速区间
    paces: PaceZones               # E/M/T/I/R 五档配速

    phases: list[Phase]            # 训练阶段列表

    status: Literal["draft", "active", "completed"]
    created_at: datetime
    updated_at: datetime

class PaceZones:
    """配速区间，内部统一使用数值，展示层转换为 min/km 字符串"""
    easy_low: float         # m/s (如 2.56 ≈ 6:30 min/km)
    easy_high: float        # m/s (如 2.78 ≈ 6:00 min/km)
    marathon_low: float     # m/s
    marathon_high: float    # m/s
    threshold_low: float    # m/s
    threshold_high: float   # m/s
    interval_low: float     # m/s
    interval_high: float    # m/s
    repetition_low: float   # m/s
    repetition_high: float  # m/s

    def display(self, zone: str) -> str:
        """转换为展示用字符串，如 '6:00-6:30 min/km'"""
        ...
```

### 4.4 训练阶段 (Phase)

```python
class Phase:
    id: UUID
    plan_id: UUID

    name: Literal["base", "build", "peak", "taper"]
    week_start: int                # 起始周号 (1-based)
    week_end: int                  # 结束周号

    # 训练量指标
    weekly_volume_start: float     # 起始周跑量 (km)
    weekly_volume_end: float       # 结束周跑量 (km)

    # 强度分布
    intensity_distribution: dict   # {"easy": 0.80, "hard": 0.20}

    focus: str                     # 阶段训练重点描述

    workouts: list[DailyWorkout]   # 每日训练列表
```

### 4.5 每日训练 (DailyWorkout)

```python
class DailyWorkout:
    id: UUID
    phase_id: UUID
    plan_id: UUID
    athlete_id: UUID

    date: date
    day_of_week: str               # "Monday" - "Sunday"

    workout_type: Literal[
        "easy",         # 轻松跑
        "long",         # 长距离
        "tempo",        # 节奏跑
        "interval",     # 间歇跑
        "recovery",     # 恢复跑
        "fartlek",      # 法特莱克
        "race_pace",    # 比赛配速跑
        "hill",         # 坡度训练
        "rest",         # 休息日
        "cross_train"   # 交叉训练
    ]

    # 计划指标 (数值型，展示层转换为字符串)
    planned_distance: float        # 计划距离 (km)
    planned_duration: int          # 计划时长 (minutes)
    target_pace_low: float | None  # 目标配速下限 (m/s)
    target_pace_high: float | None # 目标配速上限 (m/s)
    target_hr_zone: int            # 目标心率区间 (1-5)
    estimated_tss: float           # 预估训练压力分数

    # 结构化训练步骤 (用于生成 FIT Workout)
    structure: list[WorkoutStep]

    # 文字描述 (AI 生成)
    description: str               # 训练说明
    notes: str                     # 教练建议/注意事项

    # 执行状态
    status: Literal["planned", "completed", "skipped", "modified"]
    actual_activity_id: str | None # 关联手表实际活动数据

    # 调整记录
    adjustment_reason: str | None  # AI 调整原因
    original_workout: dict | None  # 调整前的原始计划
```

### 4.6 训练完成度 (WorkoutCompletion)

```python
class WorkoutCompletion:
    """计划 vs 实际的结构化对比，用于 AI 反馈闭环"""
    id: UUID
    workout_id: UUID
    activity_id: str               # 关联手表实际活动

    # 计划 vs 实际
    planned_distance: float        # km
    actual_distance: float         # km
    planned_avg_pace_mps: float    # m/s
    actual_avg_pace_mps: float     # m/s
    planned_hr_zone: int
    actual_avg_hr: int             # bpm

    # 偏差分析
    distance_deviation_pct: float  # (actual - planned) / planned
    pace_deviation_pct: float
    compliance_score: float        # 0-1, 综合完成度评分

    # AI 可用的结构化摘要
    deviation_summary: str         # 如 "跑量完成80%, 配速偏慢5%"

    created_at: datetime
```

### 4.7 训练步骤 (WorkoutStep)

```python
class WorkoutStep:
    step_order: int                # 步骤顺序

    step_type: Literal[
        "warmup",       # 热身
        "active",       # 主训练段
        "recover",      # 恢复段 (间歇中)
        "cooldown",     # 放松
        "rest"          # 完全休息
    ]

    # 持续条件
    duration_type: Literal["time", "distance", "open"]
    duration_value: float | None   # 秒 或 米

    # 目标条件 (按 target_type 分类，类型安全)
    target_type: Literal["pace", "heart_rate", "open"]
    target_pace_low: float | None      # m/s (仅 target_type="pace")
    target_pace_high: float | None     # m/s
    target_hr_low: int | None          # bpm (仅 target_type="heart_rate")
    target_hr_high: int | None         # bpm

    # 间歇重复
    repeat_count: int | None       # 重复次数 (仅 interval 用)
    repeat_steps: list["WorkoutStep"] | None  # 重复的子步骤

    description: str               # 步骤描述 (如 "5:00 配速跑 1km")
```

### 4.8 手表数据模型

```python
class Activity:
    """手表活动记录"""
    id: str
    date: datetime
    sport: str                     # "running", "cycling", etc.
    distance: float                # 距离 (km)
    duration: int                  # 时长 (seconds)
    avg_pace: str                  # 平均配速
    avg_heart_rate: int            # 平均心率
    max_heart_rate: int            # 最大心率
    calories: int
    elevation_gain: float          # 累计爬升 (m)
    avg_cadence: int               # 平均步频
    training_effect: float         # 训练效果 (1.0-5.0)

class HealthStats:
    """每日健康指标"""
    date: date
    resting_heart_rate: int
    hrv: float                     # 心率变异性 (ms)
    body_battery: int              # 身体电量 (0-100, Garmin)
    stress_level: int              # 压力水平 (0-100)
    spo2: float                    # 血氧 (%)

class SleepData:
    """睡眠数据"""
    date: date
    total_sleep: int               # 总睡眠 (minutes)
    deep_sleep: int                # 深睡 (minutes)
    light_sleep: int               # 浅睡 (minutes)
    rem_sleep: int                 # REM (minutes)
    awake_time: int                # 清醒 (minutes)
    sleep_score: int               # 睡眠评分 (0-100)

class FitnessMetrics:
    """体能评估"""
    vo2_max: float                 # 最大摄氧量
    training_load: float           # 训练负荷 (7天)
    training_status: str           # "Productive" / "Maintaining" / "Detraining" / "Overreaching"
    recovery_time: int             # 建议恢复时间 (hours)
    lactate_threshold_hr: int      # 乳酸阈心率 (bpm)
    lactate_threshold_pace: str    # 乳酸阈配速
```

---

## 5. AI 引擎设计

### 5.1 核心原则

**确定性逻辑用代码，AI 做个性化微调：**

| 用代码实现 | 用 AI 生成 |
|-----------|-----------|
| VDOT 计算 (查表+插值) | 每日具体训练安排 |
| 配速区间推算 | 根据疲劳/睡眠的强度微调 |
| 周期化阶段划分 | 训练描述和教练建议 |
| 周跑量递增规则 | 异常情况处理 (伤病/天气) |
| 心率区间计算 | 交叉训练建议 |

### 5.2 LLM Adapter 抽象

```python
class LLMAdapter(ABC):
    """LLM 适配器抽象基类"""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        output_schema: dict,        # JSON Schema
        temperature: float = 0.3,   # 训练计划需要低随机性
    ) -> dict:
        """调用 LLM 并返回结构化 JSON"""
        ...

class ClaudeAdapter(LLMAdapter):
    """Anthropic Claude adapter"""
    # 使用 anthropic SDK + output_config json_schema

class OpenAIAdapter(LLMAdapter):
    """OpenAI GPT adapter"""
    # 使用 openai SDK + response_format json_schema
```

### 5.3 Prompt 管理

Prompt 存为独立 Markdown 文件，支持版本管理和迭代：

```
src/hara/ai/prompts/
├── system.md               # System prompt (固定部分)
├── context.md.jinja2        # Context prompt 模板 (Jinja2)
├── generate_plan.md.jinja2  # 生成计划 task prompt
├── adjust_daily.md.jinja2   # 每日调整 task prompt
└── review_week.md.jinja2    # 周回顾 task prompt
```

- 使用 Jinja2 模板引擎渲染动态变量
- 模板文件纳入 git 版本管理，每次 prompt 变更有 commit 记录
- config.py 中可指定 prompt 目录路径，方便 A/B 测试
- 后续可扩展为从数据库加载 prompt 版本

### 5.4 Prompt 架构

**System Prompt (固定):**
```
你是一位专业跑步教练，精通以下训练体系：
- Jack Daniels VDOT 训练法
- 80/20 极化训练法
- 周期化训练理论 (base/build/peak/taper)

核心原则：
1. 严格使用系统提供的配速区间，不自行计算配速
2. 遵循 80/20 强度分布（80% easy, 20% hard）
3. 周跑量增幅不超过 10%，每 3-4 周安排减量周
4. 优先保证恢复，宁可少练不要过度训练
5. 关注伤病风险，出现高疲劳信号时主动降低强度

硬约束（违反则输出无效）：
- 不得将配速设定在 R-pace 以上或 E-pace 以下 30s/km
- 不得将单次训练距离设定为周跑量的 50% 以上
- 不得连续安排 3 天以上高强度训练（tempo/interval/race_pace/hill）
- 不得在 taper 阶段安排新的高强度类型
- 调整当日训练时，workout_type 变更范围限于相邻强度档（如 tempo→easy 可以，tempo→interval 不可以）

可调范围（AI 可自主决定，需在 adjustment_reason 中说明）：
- 当日距离 ±30%
- 当日强度降档（如 interval→tempo→easy）
- 将训练日改为 rest/recovery（极端疲劳时）
- 调整间歇组数 ±2 组

输出格式：严格按照提供的 JSON Schema (v1alpha1) 输出
```

**Context Prompt (动态构建):**
```
运动员信息:
- VDOT: {vdot}, 目标: {goal_race} {target_time}
- 配速区间: E={easy_pace}, M={marathon_pace}, T={threshold_pace}, I={interval_pace}, R={rep_pace}

当前训练阶段: {phase_name} (第{current_week}/{total_weeks}周)
本周计划跑量: {weekly_volume}km

近期训练数据 (过去7天):
{recent_activities_summary}

近期计划完成度:
- 7天平均完成度: {avg_compliance_score}
- 跑量偏差趋势: {distance_deviation_trend} (如 "连续3天低于计划15%")
- 配速偏差趋势: {pace_deviation_trend}

今日身体状态:
- 睡眠: {sleep_score}分 (基线: {baseline_sleep_score}分), {total_sleep}小时 (深睡{deep_sleep_pct}%)
- HRV: {hrv}ms (7天基线: {baseline_hrv}ms, 偏差: {hrv_deviation}%)
- 静息心率: {resting_hr}bpm (7天基线: {baseline_rhr}bpm, 偏差: {rhr_deviation}%)
- Body Battery: {body_battery}/100
- 训练负荷: {training_load} ({training_status})
- 建议恢复时间: {recovery_time}小时
```

**Task Prompt (按场景):**

1. `generate_plan`: 生成完整周期化训练计划
2. `adjust_daily`: 根据当日身体状态调整今天训练
3. `review_week`: 周回顾 + 下周建议

### 5.5 Schema 分层策略

LLM Schema、Domain Model、DB Model 之间的关系：

```
Domain Model (Pydantic) ← 单一事实源
    ├── LLM Output Schema   ← Domain 的子集，自动生成，附加 description 辅助 LLM
    ├── DB Model (SQLAlchemy) ← 映射 Domain，含索引/约束
    └── API Schema           ← 面向前端的视图
```

- Schema 通过版本号管理（如 `v1alpha1`），prompt 中注明版本
- LLM Schema 从 Domain Model 自动派生，保证枚举值、字段名一致
- 转换函数显式连接各层：`LLMOutput → DailyWorkout`、`DailyWorkout → SQLAlchemy Row`

### 5.6 LLM 输出 Schema

使用 JSON Schema 强制 LLM 输出结构化数据。**枚举值必须与 DailyWorkout.workout_type 完全一致**：

```json
{
  "$schema_version": "v1alpha1",
  "type": "object",
  "properties": {
    "workouts": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "date": {"type": "string", "format": "date"},
          "workout_type": {
            "type": "string",
            "enum": ["easy", "long", "tempo", "interval", "recovery", "fartlek", "race_pace", "hill", "rest", "cross_train"],
            "description": "easy=轻松跑, long=长距离, tempo=节奏跑, interval=间歇跑, recovery=恢复跑, fartlek=法特莱克, race_pace=比赛配速跑, hill=坡度训练, rest=休息日, cross_train=交叉训练"
          },
          "planned_distance_km": {"type": "number", "description": "计划距离，单位 km"},
          "planned_duration_min": {"type": "integer", "description": "计划时长，单位 min"},
          "target_pace": {"type": "string", "description": "目标配速范围，如 '5:30-5:45' min/km，仅用于展示"},
          "target_hr_zone": {"type": "integer", "minimum": 1, "maximum": 5, "description": "目标心率区间 1-5"},
          "estimated_tss": {"type": "number", "description": "预估训练压力分数"},
          "description": {"type": "string", "description": "训练说明"},
          "notes": {"type": "string", "description": "教练建议/注意事项"},
          "structure": {
            "type": "array",
            "description": "结构化训练步骤，用于生成 FIT Workout",
            "items": {
              "type": "object",
              "properties": {
                "step_type": {
                  "type": "string",
                  "enum": ["warmup", "active", "recover", "cooldown", "rest"]
                },
                "duration_type": {
                  "type": "string",
                  "enum": ["time", "distance", "open"]
                },
                "duration_value": {"type": "number", "description": "秒 (time) 或 米 (distance)，open 时为 null"},
                "target_type": {
                  "type": "string",
                  "enum": ["pace", "heart_rate", "open"]
                },
                "target_pace_low": {"type": "number", "description": "配速下限 m/s，仅 target_type=pace 时填写"},
                "target_pace_high": {"type": "number", "description": "配速上限 m/s，仅 target_type=pace 时填写"},
                "target_hr_low": {"type": "integer", "description": "心率下限 bpm，仅 target_type=heart_rate 时填写"},
                "target_hr_high": {"type": "integer", "description": "心率上限 bpm，仅 target_type=heart_rate 时填写"},
                "repeat_count": {"type": "integer", "description": "重复次数，仅间歇步骤填写"},
                "description": {"type": "string"}
              },
              "required": ["step_type", "duration_type", "target_type", "description"]
            }
          }
        },
        "required": ["date", "workout_type", "planned_distance_km", "description", "structure"]
      }
    },
    "weekly_summary": {"type": "string"},
    "coach_notes": {"type": "string"}
  },
  "required": ["workouts", "weekly_summary", "coach_notes"]
}
```

### 5.7 输出验证

LLM 输出后经过三层验证：

**Layer 1: Schema 验证 (Pydantic)**
- 类型正确、必填字段完整
- 枚举值在允许范围内
- 失败 → 直接拒绝，重试（最多 3 次）

**Layer 2: 硬约束校验 (reject)**
违反则拒绝输出，触发 LLM 重新生成：
- 配速超出 R-pace 或慢于 E-pace 30s/km 以上
- 连续高强度训练超过 2 天
- 单次训练距离超过周跑量 50%
- workout_type 与 structure 步骤不匹配（如 type=easy 但有 interval 步骤）

**Layer 3: 软约束校验 (warn)**
违反时记录警告日志，输出仍然有效，供用户/开发者审查：
- 周总跑量偏离计划范围超过 ±15%
- 强度分布偏离 80/20 目标（超出 75/25 ~ 85/15）
- 长距离跑后未安排恢复日
- taper 阶段周跑量未递减

**重试策略:**
- 硬约束失败：附带失败原因重新调用 LLM（最多 3 次）
- 3 次失败后：返回错误，不生成计划，记录失败日志供调试

---

## 6. 手表数据集成

### 6.1 Provider 抽象接口

```python
class WatchProvider(ABC):
    """手表数据 Provider 抽象基类"""

    @abstractmethod
    async def authenticate(self, credentials: dict) -> bool:
        """认证连接"""
        ...

    @abstractmethod
    async def get_activities(
        self, start_date: date, end_date: date
    ) -> list[Activity]:
        """获取活动列表"""
        ...

    @abstractmethod
    async def get_health_stats(self, date: date) -> HealthStats:
        """获取健康指标"""
        ...

    @abstractmethod
    async def get_sleep(self, date: date) -> SleepData:
        """获取睡眠数据"""
        ...

    @abstractmethod
    async def get_fitness_metrics(self) -> FitnessMetrics:
        """获取体能评估数据"""
        ...
```

### 6.2 佳明 (Garmin) 集成

**Phase 1: python-garminconnect**
- 非官方库，通过模拟登录获取数据
- 支持 100+ 端点
- 数据覆盖: Activities, Sleep, HRV, Body Battery, VO2Max, Training Status
- ⚠️ **风险**: 非官方逆向 API，Garmin 可能随时封禁；见 §6.4 凭据管理

**Phase 1.5: 官方 Garmin Connect Developer API（优先推进）**
- OAuth 2.0 PKCE 认证（彻底替代用户名密码方案）
- Health API: 每日健康指标
- Activity API: 活动数据
- Training API: 推送训练计划到手表
- 需要申请 Garmin Connect Developer Program
- **建议在 Phase 1 功能验证后立即启动申请**

### 6.3 高驰 (COROS) 集成

> **Phase 1 不包含 COROS 支持。** FIT 文件无法提供完整的睡眠/HRV/Body Battery 数据，
> 每日调整依赖这些数据，数据缺失会导致 AI 调整质量下降。Phase 1 专注 Garmin，
> COROS 在数据通路验证后再引入。

**Phase 2: FIT 文件上传（仅活动数据）**
- 用户从 COROS App 导出 FIT 文件上传
- 使用 garmin-fit-sdk 解析
- **仅提取: Activities（距离/配速/心率）**
- ⚠️ 不含睡眠/HRV/Body Battery，每日调整功能降级为"仅基于活动完成度"

**Phase 3: Terra API**
- 第三方数据聚合平台
- 提供 COROS 数据的 JSON/FIT 格式访问
- Webhook 实时推送新数据

**后期: COROS 官方合作**
- 申请 COROS 合作伙伴 API
- 或通过 TrainingPeaks 集成推送训练计划

### 6.4 凭据管理策略

**核心原则：凭据不入数据库。**

```
凭据存储分层:
├── 系统密钥链 (keyring)     ← 用户名/密码（仅 Phase 1 python-garminconnect 需要）
├── 本地加密缓存             ← session token / OAuth refresh token
│   └── ~/.hara/sessions/    # 文件权限 0600，AES-256 加密
└── 数据库                   ← 仅存 watch_provider 类型，不存任何凭据
```

**CLI 认证流程:**
```bash
hara connect garmin
# 1. 交互式输入用户名/密码（不回显）
# 2. 存入系统 keyring（macOS Keychain / Linux Secret Service）
# 3. 登录获取 session token，加密缓存到 ~/.hara/sessions/
# 4. 后续操作使用 session token，过期时自动刷新
```

**安全要求:**
- 不在日志、错误信息中输出凭据
- session 文件设置 `0600` 权限
- 支持 `hara disconnect garmin` 清除所有本地凭据
- 文档明确标注 python-garminconnect 方案的风险（非官方、可能被封禁）

---

## 7. FIT Workout 文件生成

### 7.1 FIT 文件结构

使用 `garmin-fit-sdk` 生成标准 FIT Workout 文件：

```
FIT Workout File:
├── File ID Message
│   └── type: "workout"
├── Workout Message
│   ├── workout_name: "Tempo Run 8km"
│   ├── sport: "running"
│   └── num_valid_steps: N
├── Workout Step Messages (按顺序)
│   ├── Step 1: Warmup
│   │   ├── intensity: "warmup"
│   │   ├── duration_type: "time" (600s = 10min)
│   │   └── target: "open" (自由配速)
│   ├── Step 2: Active (主训练)
│   │   ├── intensity: "active"
│   │   ├── duration_type: "distance" (6000m = 6km)
│   │   ├── target_type: "speed"
│   │   ├── target_low: 3.33 m/s (5:00 min/km)
│   │   └── target_high: 3.45 m/s (4:50 min/km)
│   └── Step 3: Cooldown
│       ├── intensity: "cooldown"
│       ├── duration_type: "time" (600s = 10min)
│       └── target: "open"
└── End of File
```

### 7.2 间歇训练示例

```
间歇训练: 5 x 1km @ I-pace, 恢复 400m jog

Workout Steps:
├── Step 1: Warmup (15min, open)
├── Step 2: Repeat (count: 5)
│   ├── Step 2a: Active (1000m, pace 4:20-4:35)
│   └── Step 2b: Recover (400m, open/easy)
└── Step 3: Cooldown (10min, open)
```

### 7.3 配速转换

FIT 文件使用 m/s 作为速度单位，系统内部统一使用 m/s：
```
min/km → m/s: 1000 / (minutes * 60 + seconds)
m/s → min/km: 1000 / speed_mps → 转为 mm:ss 格式

示例: 5:00 min/km = 1000 / 300 = 3.333 m/s
示例: 4:30 min/km = 1000 / 270 = 3.704 m/s
```

提供 `training/pacing.py` 中的工具函数：
```python
def minkm_to_mps(pace_str: str) -> float:
    """'5:00' → 3.333"""

def mps_to_minkm(speed: float) -> str:
    """3.333 → '5:00'"""

def pace_range_display(low_mps: float, high_mps: float) -> str:
    """(2.78, 2.56) → '6:00-6:30 min/km'"""
```

### 7.4 FIT Workout 导入手表

生成 .fit 文件后，用户需要将其导入手表执行。不同平台的路径不同：

**Garmin:**
```
方式 1 (手动): 生成 .fit → 上传到 Garmin Connect Web → 自动同步到手表
方式 2 (自动): python-garminconnect 支持上传 Workout → 直接推送到手表
方式 3 (Phase 1.5): 官方 Training API → 推送训练计划到手表
```
- Phase 1 优先实现方式 2，`hara workout push` 命令自动上传
- 上传失败时 fallback 到方式 1，提示用户手动上传

**COROS (Phase 2+):**
```
方式 1 (手动): 生成 .fit → 通过 COROS App 导入
方式 2 (后期): TrainingPeaks 集成 → 自动推送
```
- Phase 2 仅支持手动方式，CLI 输出文件路径和导入说明

---

## 8. 训练科学模块

### 8.1 VDOT 计算器

基于 Jack Daniels 的 VDOT 表，实现比赛成绩与 VDOT 值的双向转换：

- 输入: 比赛距离 + 完赛时间 → 输出: VDOT 值
- 输入: VDOT 值 → 输出: 各距离预测成绩
- 查表 + 线性插值实现平滑计算

关键参考值：
| VDOT | 5K | 10K | 半马 | 全马 |
|------|-----|------|------|------|
| 30 | 27:40 | 57:27 | 2:12:06 | 4:37:40 |
| 40 | 21:06 | 43:48 | 1:40:18 | 3:30:35 |
| 50 | 17:03 | 35:22 | 1:20:27 | 2:49:42 |
| 60 | 14:17 | 29:39 | 1:07:27 | 2:21:05 |

### 8.2 配速区间计算

VDOT → 五档训练配速 (Daniels 体系)：

| 区间 | 用途 | 强度 | 示例 (VDOT=45) |
|------|------|------|----------------|
| E-pace | 轻松跑/长距离 | 65-79% VO2Max | 5:45-6:15 min/km |
| M-pace | 马拉松配速跑 | ~80% VO2Max | 5:15 min/km |
| T-pace | 节奏跑/乳酸阈 | ~88% VO2Max | 4:50 min/km |
| I-pace | 间歇跑 | ~98% VO2Max | 4:25 min/km |
| R-pace | 重复跑/冲刺 | >100% VO2Max | 4:00 min/km |

### 8.3 周期化规划

根据目标赛事日期倒推，自动分配训练阶段：

```
总周数 → 阶段分配:

Base  (基础期): 30% — 建立有氧基础，提升周跑量
Build (进阶期): 30% — 引入速度训练，提升强度
Peak  (巅峰期): 25% — 赛事专项训练，模拟比赛
Taper (减量期): 15% — 逐步减量，恢复体能

示例: 16周备赛计划
├── Base:  Week 1-5  (5周)
├── Build: Week 6-10 (5周)
├── Peak:  Week 11-14 (4周)
└── Taper: Week 15-16 (2周)
```

### 8.4 周跑量规划

```
规则:
- 起始周跑量 = 运动员当前周跑量 (从手表数据获取)
- 每周增幅 ≤ 10%
- 每 3-4 周安排减量周 (减少 20-30%)
- Peak 阶段达到最大周跑量
- Taper 阶段逐步减至 40-60%

示例 (当前周跑量 40km, 16周全马计划):
Week 1:  40km  (基础)
Week 2:  44km
Week 3:  48km
Week 4:  38km  ← 减量周
Week 5:  50km
...
Week 13: 70km  ← 峰值
Week 14: 55km  ← 减量
Week 15: 45km  ← taper
Week 16: 30km  ← 赛前周
```

---

## 9. 项目结构

```
hara/
├── pyproject.toml                  # 项目配置 + 依赖
├── README.md
├── alembic.ini                     # Alembic 配置
├── alembic/                        # 数据库迁移
│   ├── env.py
│   └── versions/
├── src/hara/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app 入口
│   ├── cli.py                      # Typer CLI 入口
│   ├── config.py                   # Pydantic Settings
│   │
│   ├── models/                     # Pydantic + SQLAlchemy 数据模型
│   │   ├── __init__.py
│   │   ├── athlete.py              # Athlete, BaselineMetrics
│   │   ├── goal.py                 # RaceGoal
│   │   ├── plan.py                 # TrainingPlan, Phase
│   │   ├── workout.py              # DailyWorkout, WorkoutStep, WorkoutCompletion
│   │   └── watch_data.py           # Activity, HealthStats, SleepData, FitnessMetrics
│   │
│   ├── providers/                  # 手表数据 Provider
│   │   ├── __init__.py
│   │   ├── base.py                 # WatchProvider 抽象基类
│   │   ├── garmin.py               # GarminProvider
│   │   ├── coros.py                # COROSProvider
│   │   └── fit_file.py             # FitFileProvider (通用FIT解析)
│   │
│   ├── ai/                         # AI 引擎
│   │   ├── __init__.py
│   │   ├── engine.py               # AIEngine 调度器
│   │   ├── adapters/
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # LLMAdapter 抽象基类
│   │   │   ├── claude.py           # Claude adapter
│   │   │   └── openai_adapter.py   # OpenAI adapter
│   │   ├── prompts/
│   │   │   ├── system.md           # System prompt (Markdown)
│   │   │   ├── context.md.jinja2   # Context prompt 模板
│   │   │   ├── generate_plan.md.jinja2  # 生成计划模板
│   │   │   ├── adjust_daily.md.jinja2   # 每日调整模板
│   │   │   ├── review_week.md.jinja2    # 周回顾模板
│   │   │   └── loader.py          # Prompt 加载与渲染
│   │   └── schemas/
│   │       ├── __init__.py
│   │       └── training_plan.py    # JSON Schema 定义
│   │
│   ├── training/                   # 训练科学模块
│   │   ├── __init__.py
│   │   ├── vdot.py                 # VDOT 计算器
│   │   ├── pacing.py               # 配速计算
│   │   ├── zones.py                # 心率/配速区间
│   │   └── periodization.py        # 周期化规划
│   │
│   ├── fit/                        # FIT 文件处理
│   │   ├── __init__.py
│   │   ├── reader.py               # 解析 FIT 活动文件
│   │   ├── writer.py               # 生成 FIT Workout 文件
│   │   └── converter.py            # 数据格式转换
│   │
│   ├── services/                   # 业务编排层
│   │   ├── __init__.py
│   │   ├── planner.py              # 训练计划生成
│   │   ├── daily_adjust.py         # 每日调整
│   │   └── sync.py                 # 数据同步
│   │
│   ├── api/                        # FastAPI 路由
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── athletes.py
│   │       ├── goals.py
│   │       ├── plans.py
│   │       └── workouts.py
│   │
│   └── db/                         # 数据库
│       ├── __init__.py
│       ├── database.py             # Engine + Session
│       └── repositories.py         # CRUD 操作
│
└── tests/
    ├── __init__.py
    ├── test_vdot.py
    ├── test_pacing.py
    ├── test_periodization.py
    ├── test_fit_writer.py
    ├── test_ai_engine.py
    └── test_services.py
```

---

## 10. CLI 命令设计

```bash
# 初始化
hara init                           # 交互式初始化 (手表类型, AI模型, API keys)

# 手表连接
hara connect garmin                  # 交互式连接佳明账号 (凭据存入系统 keyring)
hara disconnect garmin               # 清除所有本地凭据和 session
# hara connect coros --fit-dir ./fits  # Phase 2: 设置高驰 FIT 文件目录

# 目标设定
hara goal set                        # 交互式设定比赛目标
hara goal list                       # 列出所有目标

# 数据同步
hara sync                            # 同步手表最新数据
hara sync --days 30                  # 同步最近30天数据

# 训练计划
hara plan generate                   # 生成完整训练计划
hara plan show                       # 显示当前计划概览
hara plan show --week 3              # 显示第3周详情
hara plan today                      # 查看今天训练 (含AI调整)

# Workout 导出
hara workout export                  # 导出今天训练的 FIT 文件
hara workout export --week           # 导出本周所有训练
hara workout export --output ./fits  # 指定输出目录
hara workout push                    # 导出并上传到 Garmin Connect (自动同步到手表)

# 查看状态
hara status                          # 综合状态 (训练进度, 健康指标, 下次训练)
```

---

## 11. 实现步骤

### Step 1: 项目脚手架
- 创建 `pyproject.toml`，声明所有依赖
- 创建 `src/hara/` 包结构
- 配置 `src/hara/config.py` (Pydantic Settings, .env)
- 创建 `src/hara/main.py` (FastAPI app)
- 创建 `src/hara/cli.py` (Typer CLI)
- **验证**: `uv run python -c "from hara.main import app; print('OK')"`

### Step 2: 数据模型 + 数据库
- 定义所有 Pydantic 模型 (models/)
- 定义 SQLAlchemy ORM 模型 (db/)
- 配置 Alembic 迁移
- 实现基础 CRUD Repository
- **验证**: Alembic migration 成功，模型 CRUD 正常

### Step 3: 训练科学模块
- 实现 VDOT 计算器 (查表 + 插值)
- 实现配速区间计算 (VDOT → E/M/T/I/R)
- 实现心率区间计算
- 实现周期化规划器
- **验证**: `pytest tests/test_vdot.py tests/test_pacing.py` 通过

### Step 4: 手表数据 Provider
- 实现 WatchProvider 抽象接口
- 实现 GarminProvider (python-garminconnect)
- 实现 FitFileProvider (通用 FIT 解析)
- ~~实现 COROSProvider~~ (Phase 2，Phase 1 不实现)
- 实现凭据管理 (keyring + session cache)
- **验证**: Provider contract tests (mock HTTP) + 本地真实账号 smoke test

### Step 5: AI 引擎
- 实现 LLMAdapter 抽象 + ClaudeAdapter + OpenAIAdapter
- 编写 System Prompt 和 Prompt 模板
- 定义 JSON Schema
- 实现 AIEngine 调度器 (prompt 构建 + 调用 + 验证)
- **验证**: 调用 API 生成训练计划，Pydantic 验证通过

### Step 6: FIT Workout 文件生成
- 实现 FIT 文件读取器
- 实现 FIT Workout 编码器 (garmin-fit-sdk)
- 实现 DailyWorkout → FIT Workout 转换
- **验证**: 生成的 .fit 文件可被 SDK 反向解析

### Step 7: 业务编排 + API/CLI
- 实现 Planner 服务 (完整流程编排)
- 实现 DailyAdjust 服务
- 实现 Sync 服务
- 创建 FastAPI 路由
- 创建 CLI 命令
- **验证**: 端到端测试通过

### Step 8: 集成测试
- 端到端流程测试
- FIT 文件验证
- AI 输出质量检验
- README 使用说明

---

## 12. 验证计划

### 12.1 单元测试
- **训练科学**: VDOT/配速/周期化 — 对照 Daniels 标准表的已知值
- **配速转换**: minkm_to_mps / mps_to_minkm round-trip 精度验证
- **PaceZones**: 数值区间的合理性（E < M < T < I < R）

### 12.2 Provider Contract Tests
- Mock Garmin HTTP 响应 → 验证 GarminProvider 解析逻辑
- 使用固定 JSON fixture，不依赖真实账号，可在 CI 中运行
- 覆盖：正常响应、空数据、API 错误、认证过期

### 12.3 Schema Conformance Tests
- 固定 LLM 输出 JSON fixture → Pydantic 模型解析通过
- 覆盖所有 10 种 workout_type
- 验证硬约束校验正确 reject 违规输出
- 验证软约束校验正确生成 warning

### 12.4 FIT Round-Trip Tests
- 生成 .fit 文件 → garmin-fit-sdk 反向解析 → 比对步骤结构
- FIT 结构快照测试：固定输入 → 生成 → 二进制比对（检测 SDK 升级 regression）

### 12.5 E2E Smoke Tests
- 使用 fixture 数据（mock provider + mock LLM）跑完整流程
- 验证：数据同步 → 计划生成 → 每日调整 → FIT 导出 不抛异常
- 验证 WorkoutCompletion 偏差计算正确

### 12.6 手动验证（非 CI）
- .fit 文件导入 Garmin Connect 网页版，训练结构正确显示
- 真实 Garmin 账号端到端测试（仅本地开发环境，不入 CI）

### 12.7 AI 质量检验
- 业务规则 assertion（可自动化）：
  - 配速在 E-pace ~ R-pace 范围内
  - 周强度分布在 75/25 ~ 85/15 之间
  - 周跑量递增 ≤ 10%
  - 连续高强度 ≤ 2 天
- 输出样本人工审查（定期抽检，不阻塞 CI）

---

## 13. 未来扩展

- **Phase 1.5**: Garmin 官方 API (OAuth 2.0 PKCE)，替代 python-garminconnect
- **Phase 2**: COROS 支持 (FIT 文件上传，仅活动数据) + Terra API
- **Phase 3**: Training API 直推训练计划到手表 + TrainingPeaks 集成
- **Phase 4**: Web/App 前端 + 用户系统 (JWT + user scoped resources)
- **Phase 5**: 多运动扩展 (骑行、游泳、铁三)
