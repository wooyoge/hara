# Hara

[English](README.md) | 中文

基于 AI 的个性化跑步训练计划生成器，根据你的比赛目标和每日健康数据创建自适应训练计划。

## 功能特性

- 🎯 **目标导向**: 设定比赛目标（5K、10K、半马、全马）和目标时间
- 🤖 **AI 驱动**: 支持多个 AI 提供商（Claude、ChatGPT）生成科学的训练计划
- 📊 **VDOT 体系**: 基于 Jack Daniels 的 VDOT 方法计算训练配速区间
- ⌚ **佳明集成**: 从 Garmin Connect 同步活动、睡眠和健康数据
- 📱 **FIT 文件导出**: 生成可导入佳明设备的训练文件
- 🔄 **自适应训练**: 根据疲劳和恢复状态调整每日训练
- 📈 **周期化**: 实现完整的基础期/强化期/巅峰期/减量期
- ⚡ **滚动生成**: 按需生成今日训练或本周计划（快速、灵活）
- 📅 **佳明日历同步**: 自动将训练计划调度到 Garmin Connect 日历

## 安装

### 前置要求

- Python 3.12 或更高版本
- PostgreSQL 15+
- Garmin Connect 账号（用于活动同步）
- OpenAI API 密钥

### 设置步骤

1. 克隆仓库：
```bash
git clone https://github.com/yourusername/hara.git
cd hara
```

2. 安装依赖：
```bash
pip install -e .
```

3. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 填入你的凭据
```

必需的环境变量（选择一个 AI 提供商）：

**选项 A: OpenAI**
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara
DEFAULT_LLM_PROVIDER=openai
OPENAI_API_KEY=你的_openai_api_密钥
OPENAI_BASE_URL=https://api.openai.com/v1
```

**选项 B: Claude**
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/hara
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=你的_anthropic_api_密钥
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

4. 初始化数据库：
```bash
hara init
```

## 快速开始

### 方式 A: 快速设置（推荐）
```bash
hara setup
```
此交互式命令将引导你完成：
- 数据库初始化
- 佳明连接（可选）
- 运动员档案创建
- 比赛目标设定

### 方式 B: 分步设置

### 1. 初始化数据库
```bash
hara init
```

### 2. 连接佳明（可选）
```bash
hara connect garmin
```

### 3. 创建运动员档案
```bash
hara athlete-create
```
如果已连接佳明，将自动获取数据；否则需要手动输入。

### 4. 设定比赛目标
```bash
hara goal-set
```
选择比赛类型（5K/10K/半马/全马）、目标时间和比赛日期。

### 5. 同步活动数据（可选）
```bash
hara sync --days 30
```

### 6. 生成训练计划

**滚动生成（推荐）**
```bash
# 生成今日训练（快速，约 5-10 秒）
hara plan today

# 生成本周计划（7 天）
hara plan week
```

### 7. 查看训练计划
```bash
# 查看今日训练（不存在时自动生成）
hara plan today

# 强制重新生成今日训练
hara plan today --regenerate

# 查看本周计划
hara plan week

# 查看所有训练
hara plan list
```

### 8. 上传训练到佳明日历
```bash
hara workout-upload
```

## 架构

```
hara/
├── src/hara/
│   ├── models/          # Pydantic 数据模型
│   ├── db/              # SQLAlchemy ORM 和仓储
│   ├── training/        # VDOT、配速、周期化
│   ├── providers/       # Garmin Connect 集成
│   ├── ai/              # LLM 适配器和提示模板
│   ├── fit/             # FIT 文件读写
│   ├── services/        # 业务逻辑编排
│   ├── api/             # FastAPI 路由
│   └── cli.py           # Typer CLI 命令
├── alembic/             # 数据库迁移
└── tests/               # 单元测试
```

## 训练科学

Hara 使用 Jack Daniels 开发的 **VDOT 体系**计算训练配速：

### 训练类型（强度等级）

- **轻松跑 (E)**: 恢复和有氧基础建设
- **长距离 (L)**: 延长的轻松跑，提升耐力
- **恢复跑**: 非常轻松的主动恢复
- **马拉松配速 (M)**: 马拉松比赛配速
- **乳酸阈值 (T)**: 乳酸阈值训练
- **间歇跑 (I)**: VO2max 提升
- **重复跑 (R)**: 速度和跑步经济性
- **休息**: 完全休息日

### 训练方法（训练技巧）

Hara 可以变换训练方法以防止单调并针对不同的适应性：

- **标准**: 常规执行
- **坡道重复**: 上坡训练，增强力量和爆发力
- **法特莱克**: 非结构化速度游戏
- **渐进跑**: 从轻松开始，逐渐提速
- **巡航间歇**: 阈值间歇配合短恢复
- **Yasso 800s**: 10 × 800m 目标配速
- **节奏跑**: 持续阈值跑
- **田径间歇**: 基于田径场的间歇训练
- **冲刺跑**: 短距离加速冲刺（100m 提速）

训练计划遵循**周期化原则**：
- **基础期**: 建立有氧基础（占计划 40-50%）
- **强化期**: 提升强度（25-30%）
- **巅峰期**: 针对比赛的专项训练（15-20%）
- **减量期**: 赛前恢复（10-15%）

### 滚动生成

Hara 支持两种生成模式：

**滚动生成**（推荐）：
- 按需生成今日训练或本周计划
- 快速响应（今日约 5-10 秒，本周约 15-20 秒）
- 适应当前健康数据（心率、HRV、压力）
- 智能缓存：除非健康状况显著变化，否则返回现有训练
- 长期目标仍指导训练进度

**完整计划生成**：
- 预先生成完整的 N 周计划
- 较慢（根据计划长度约 30 秒-2 分钟）
- 超长计划可能超时（>12 周）
- 适用于查看整体结构

## API 使用

启动 API 服务器：
```bash
uvicorn hara.main:app --reload
```

### 端点

- `GET /health` - 健康检查
- `POST /api/athletes` - 创建运动员
- `GET /api/athletes/{id}` - 获取运动员
- `POST /api/goals` - 创建目标
- `GET /api/workouts/today` - 获取今日训练
- `POST /api/workouts/export` - 导出训练到 FIT

## 开发

### 运行测试

```bash
pytest
```

### 数据库迁移

创建新迁移：
```bash
alembic revision --autogenerate -m "描述"
```

应用迁移：
```bash
alembic upgrade head
```

## 配置

### AI 模型

Hara 支持多个 LLM 提供商：

**OpenAI**（默认）：
```env
DEFAULT_LLM_PROVIDER=openai
OPENAI_API_KEY=你的密钥
OPENAI_BASE_URL=https://api.openai.com/v1
```

**Anthropic Claude**：
```env
DEFAULT_LLM_PROVIDER=claude
ANTHROPIC_API_KEY=你的密钥
ANTHROPIC_BASE_URL=https://api.anthropic.com
```

## 故障排除

### 佳明连接问题

如果认证失败：
1. 检查凭据是否正确
2. 先尝试通过网页浏览器登录
3. 检查 Garmin Connect 是否可访问

### FIT 文件导入问题

如果佳明设备无法识别 FIT 文件：
1. 验证文件大小 > 0 字节
2. 检查文件扩展名是 `.fit`
3. 先尝试通过 Garmin Connect 网页界面导入

### 数据库重置

如果遇到重复数据或想要重新开始：
```bash
hara init
```
这将删除所有现有数据并重新创建表。

## 许可证

MIT License

## 致谢

- Jack Daniels' Running Formula 提供 VDOT 方法论
