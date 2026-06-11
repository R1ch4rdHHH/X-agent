# X-Agent：算法建模智能体系统

> **当前阶段：组 A–E MVP + D4 最小 SPA**（`http://localhost:8080`）  
> 规格见 `docs/`；包目录完成后将按功能重命名，见 `docs/development/PACKAGE_LAYOUT.md`。

## 项目目标

构建全流程自动化的算法建模智能体：用户用自然语言描述业务目标并上传数据，系统自动完成问题定义、架构搜索、训练调参、评估到上线的完整链路。内嵌 AutoML/NAS 风格的自动搜索闭环，并具备自我反思与任务定义验证能力。

## 核心设计原则

| 原则 | 说明 |
|------|------|
| 双层循环 | 内层：建模搜索环（M3→M4→M7→M8→M10→M5a→M6）；外层：任务验证环（M5b→M1c） |
| 图 DSL 优先 | 借鉴 [NADER](https://github.com/yang-ze-kang/NADER/tree/master)，用 YAML 描述架构，降低 LLM 语法错误 |
| 三通道搜索 | 贝叶斯（Optuna）+ LLM 语义推理 + 规则仲裁，非纯反思驱动 |
| 业务指标推导 | 从业务语言自动推导建模指标与代价函数，用户不手填技术指标 |
| 单机单卡 | 任务队列 + Conda/Docker 沙箱串行 GPU；元数据 Parquet，无外部 DB |
| 环境独立 | 不依赖仓库外项目；沙箱与交付物均在 X-agent 内版本化管理（ADR-012） |
| 可复现交付 | 每次实验及 loop 终点 `model_bundle/` 必含 **requirements.txt**（pip pin） |
| 文件系统为中心 | `data_lake/` 分区 Parquet + 项目目录 YAML |

## 文档导航

| 文档 | 内容 |
|------|------|
| [docs/PLAN.md](docs/PLAN.md) | 总体规划、里程碑、依赖关系 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 分层架构、双层循环、模块矩阵 |
| [docs/AGENT_SEARCH_LOOP.md](docs/AGENT_SEARCH_LOOP.md) | 内层 Agent Loop（Proposer→Modifier→Reflector）、Search Round |
| [docs/DATA_FLOW.md](docs/DATA_FLOW.md) | 端到端数据流与状态触发点 |
| [docs/INTERFACE_CONTRACTS.md](docs/INTERFACE_CONTRACTS.md) | 模块间 API 与核心数据结构 |
| [docs/CONFIG_AND_BOOTSTRAP.md](docs/CONFIG_AND_BOOTSTRAP.md) | 全局配置与启动顺序 |
| [docs/development/CELERY_REDIS_WORKER.md](docs/development/CELERY_REDIS_WORKER.md) | Celery + Redis 后台搜索与回退机制 |
| [docs/modules/](docs/modules/) | M1～M12 分模块实现规格 |
| [docs/development/](docs/development/) | 分组开发、测试、风险与决策记录 |
| [docs/schemas/](docs/schemas/) | Task Spec、DSL、Parquet、Model Bundle |

## 模块一览（M1～M12）

```
交互层     M1  任务定义（M1a 对话 / M1b 探针 / M1c 推理）+ Web UI
智能体层   M2  元分析 | M3 图架构 | M4 代码生成 | M5a/b 反思 | M6 搜索控制
执行层     M7  派发 | M8 沙箱训练 | M9 模型仓库
基础设施   M10 元数据湖 | M11 工作流 | M12 监控安全
```

## 开发分组（并行建议）

- **组 A**：M1 + M10（基础数据流）
- **组 B**：M2 / M3 / M4 / M5a / M6（核心搜索）
- **组 C**：M7 / M8 / M9（执行与部署）
- **组 D**：M11 / M12 / 前端（横切与 UI）
- **组 E**：M5b + M11 扩展（外层循环）

详见 [docs/development/PHASES_AND_GROUPS.md](docs/development/PHASES_AND_GROUPS.md)。

## 目录（实现）

```
X-agent/
├── src/xagent/              # Python 包（含 web/static SPA）
├── docs/
├── data_lake/               # 运行时（gitignore）
├── model_registry/
└── tests/
```

## 快速启动（Web Agent + 后台搜索）

默认 `config.yaml` 中 `queue.backend: celery`，内层搜索由 **Celery Worker** 执行；Web 进程只负责 API 与 UI。本地开发可不开 Worker（见下方「仅进程内」）。

### 1. 环境准备

```bash
conda activate gpt1
cd X-agent
pip install -e .
cp config.yaml.example config.yaml   # 首次建议复制并改 queue / LLM
cp .env.example .env                 # 生成 Task Spec / 质疑需 LLM
```

前端静态资源已随仓库构建在 `src/xagent/web/static/react/`。若改过 `frontend/`，需重新构建：

```bash
cd frontend && npm install && node ./scripts/build.cjs
```

### 2. 启动 Redis（Celery 模式需要）

```bash
redis-server
# 或系统服务：sudo systemctl start redis
```

### 3. 启动 Web Agent（终端 1）

```bash
cd X-agent
python -m xagent
```

- 浏览器打开 **http://127.0.0.1:8080**（端口见 `config.yaml` 的 `web.port`）
- OpenAPI：**http://127.0.0.1:8080/docs**
- 等价于 `uvicorn` 加载 `xagent.web.app:create_app`

### 4. 启动 Celery Worker（终端 2，推荐）

与 Web **分开进程**，否则搜索任务会长期停在「等待 Celery Worker」：

```bash
cd X-agent
celery -A xagent.worker.celery_app:celery_app worker --loglevel=info
```

查看推荐命令：

```bash
python -m xagent.worker
```

Worker 需能 import 当前仓库代码（`pip install -e .` 后在与 Web 相同环境中启动）。默认 **并发为 1**，长训练会串行排队。

### 5. 队列模式说明

| 模式 | `config.yaml` | 说明 |
|------|----------------|------|
| **Celery + Redis**（默认） | `queue.backend: celery` | 需 Redis + Worker；`fallback_inprocess: true` 时无 Worker 会改走进程内或约 90s 后自动回退 |
| **仅进程内**（最简本地） | `queue.backend: inprocess` | 只跑 `python -m xagent`，无需 Redis / Celery |

更细的队列语义、故障排查见 [docs/development/CELERY_REDIS_WORKER.md](docs/development/CELERY_REDIS_WORKER.md)。

### Web UI 功能（D4 SPA）

- **工作区**：创建新实验（独立 `proj_*` 会话）
- **实验库**：进行中 / 已完成 → 详情、日志、训练结果
- **Overview**：运行 1 轮 / 5 轮搜索、结束搜索；轮次审查在 **Review** 页确认后再继续

## 环境与 LLM 配置

- 推荐复用本机 **`gpt1`**（`torch 2.5.1+cu121`），`pip install -e .`
- 复制 `.env.example` → `.env`，填写 `LLM_API_KEY`、`BASE_URL`、`BASE_MODEL`
- 规格见 [docs/CONFIG_AND_BOOTSTRAP.md](docs/CONFIG_AND_BOOTSTRAP.md)

## Agent 开发约定

在 Cursor 中编辑 `X-agent/**` 时，会自动加载工作区规则  
[`.cursor/rules/xagent-development.mdc`](../.cursor/rules/xagent-development.mdc)（环境 gpt1、分组顺序、ADR、检查点）。

## 验证

```bash
pytest tests/unit -q -m "not slow"
```

---

*MVP：A–E + D4 SPA | 静态资源：`src/xagent/web/static/`*
