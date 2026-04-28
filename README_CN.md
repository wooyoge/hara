# Hara

[English](README.md) | 中文

Hara 是一个 AI 辅助跑步训练系统。它会结合比赛目标、Garmin 活动历史、睡眠和每日健康指标，生成可调整的跑步训练计划。你可以按需生成今日训练、本周 7 天计划，也可以围绕长期比赛目标查看更完整的训练结构。

## 功能概览

- **目标导向训练**：支持 5K、10K、半马、全马目标
- **每日自适应**：根据近期训练、睡眠、恢复、心率、HRV、压力等数据调整训练
- **VDOT 配速**：参考 Jack Daniels 训练体系计算训练强度
- **Garmin Connect 同步**：同步活动、分段、睡眠和健康数据
- **Garmin 训练上传**：上传训练并安排到 Garmin 日历
- **FIT 文件能力**：内置 FIT 读取、写入和转换模块
- **多 LLM 提供商**：支持 OpenAI 兼容接口和 Anthropic Claude
- **CLI 优先**：日常使用以命令行为主，也提供 FastAPI 路由方便集成

## 环境要求

- Python 3.12+
- PostgreSQL 15+
- Garmin Connect 账号，用于自动同步训练和健康数据
- 至少一个 LLM API Key：
  - `OPENAI_API_KEY`：OpenAI 或 OpenAI 兼容接口
  - `ANTHROPIC_API_KEY`：Claude

## 安装

```bash
git clone git@github.com:wooyoge/hara.git
cd hara
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

在仓库根目录创建 `.env`：

```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara

# 选择一个提供商。
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_BASE_URL=https://api.anthropic.com

# 或使用 OpenAI 兼容接口。
# DEFAULT_LLM_PROVIDER=openai
# OPENAI_API_KEY=your_openai_api_key
# OPENAI_BASE_URL=https://api.openai.com/v1
```

初始化数据库：

```bash
hara init
```

注意：`hara init` 会删除并重建应用表。首次安装可以使用；如果已有本地数据，请确认确实需要重置后再运行。

## 快速开始

推荐使用向导：

```bash
hara setup
```

向导会依次完成数据库初始化、Garmin 登录、运动员档案创建、比赛目标设置，以及近 30 天数据同步。

也可以手动执行：

```bash
hara init
hara connect garmin
hara athlete-create
hara goal-set
hara sync --days 30
hara plan today
```

## 日常工作流

生成或查看今日训练：

```bash
hara plan today
```

强制基于最新健康数据重新生成：

```bash
hara plan today --regenerate
```

生成未来 7 天计划：

```bash
hara plan week
```

查看已保存训练：

```bash
hara plan list
```

上传今日训练到 Garmin Connect 并安排到日历：

```bash
hara workout-upload
```

上传指定日期训练：

```bash
hara workout-upload --date 2026-05-01
```

完成训练后同步最近数据：

```bash
hara sync --days 7
```

## 训练模型

Hara 将规则化跑步训练结构和 LLM 规划结合起来：

- **VDOT 与配速**：估算轻松跑、阈值跑、间歇跑、重复跑、马拉松配速、恢复跑和长距离训练强度
- **周期化**：围绕基础期、强化期、巅峰期和减量期安排训练重点
- **每日调整**：根据恢复状态和已完成训练，避免机械执行过期计划
- **滚动生成**：优先生成当前真正需要的训练，让计划能响应最新数据

支持的训练方法包括标准跑、坡道重复、法特莱克、渐进跑、巡航间歇、Yasso 800s、节奏跑、田径场间歇和 strides。

## 项目结构

```text
hara/
├── src/hara/
│   ├── ai/              # LLM 适配器、Schema 和提示词模板
│   ├── api/             # FastAPI 路由
│   ├── db/              # SQLAlchemy 模型和仓储
│   ├── fit/             # FIT 读取、写入和转换
│   ├── models/          # 领域模型
│   ├── providers/       # Garmin 和文件数据提供方
│   ├── services/        # 计划生成、同步和每日调整编排
│   ├── training/        # VDOT、配速、心率区间和周期化
│   ├── cli.py           # Typer CLI
│   └── main.py          # FastAPI 应用
├── alembic/             # 数据库迁移
├── alembic.ini
└── pyproject.toml
```

## API

启动 API 服务：

```bash
uvicorn hara.main:app --reload
```

当前包含 athletes、goals、plans、workouts 等路由组。健康检查：

```bash
curl http://127.0.0.1:8000/health
```

## 开发

安装开发依赖：

```bash
pip install -e ".[dev]"
```

运行测试：

```bash
pytest
```

创建数据库迁移：

```bash
alembic revision --autogenerate -m "描述变更"
```

应用迁移：

```bash
alembic upgrade head
```

## 故障排除

### Garmin 登录失败

先确认同一账号可以在 Garmin Connect 网页端登录。有些账号需要先完成网页登录或额外验证，CLI 访问才会正常。

### 健康数据不足

如果生成今日训练时上下文不足，可以同步更长时间窗口：

```bash
hara sync --days 90
```

### 重置数据库

仅在确认要删除本地数据时使用：

```bash
hara init
```

### FIT 或 Garmin 上传失败

先确认目标日期已有训练，再重新上传：

```bash
hara plan today
hara workout-upload
```

## 许可证

MIT License

## 致谢

- Jack Daniels' Running Formula 提供 VDOT 训练框架
