# 全局配置与启动顺序

## 1. config.yaml 规范

```yaml
# 路径：X-agent/config.yaml（实现阶段创建）

embedding:
  provider: sentence_transformers  # sentence_transformers | openai
  model: all-MiniLM-L6-v2
  dimension: 384
  api_key: null              # openai 时 env/OPENAI_API_KEY

faiss:
  index_type: IndexFlatIP    # 首期平坦索引；归一化向量用内积
  persist: true

llm:
  provider: openai_compatible   # openai | openai_compatible | azure | local
  api_key: env/LLM_API_KEY
  base_url: env/BASE_URL        # 空 → 默认 https://api.openai.com/v1
  model: env/BASE_MODEL         # 如 glm-5.1、gpt-4o
  temperature: 0.2
  max_tokens: 4096
  timeout_sec: 120

storage:
  data_lake_path: ./data_lake
  model_registry_path: ./model_registry
  optuna_study_dir: ./data_lake/optuna_studies

execution:
  sandbox_type: conda       # conda | docker
  conda_env_name: xagent-sandbox
  sandbox_spec_path: ./environments/xagent-sandbox/environment.yml  # ADR-012：仅仓库内环境
  forbid_external_mounts: true
  pip_freeze_on_success: true   # M8 写入 model_bundle/requirements.txt
  docker_image: null
  gpu_count: 1
  gpu_util_threshold: 0.10  # nvidia-smi 低于此视为空闲
  max_task_timeout_seconds: 3600
  max_retries: 2
  dry_run_timeout_sec: 30
  ml_allow_cpu_while_gpu_busy: true  # ADR-010：ML 基线可不占 GPU 队列
  ml_runners_dir: ./src/runners

search:
  budget_total: 50
  stagnation_rounds: 10
  insight_every_n_experiments: 5
  bo_startup_trials: 5

workflow:
  poll_interval_sec: 5
  max_concurrent_projects: 1   # 单机默认 1

monitoring:
  prometheus_port: 9090
  log_level: INFO
  log_format: json             # structlog

security:
  ast_forbidden_imports:
    - os
    - subprocess
    - sys
  ast_forbidden_calls:
    - eval
    - exec
    - __import__

web:
  host: 0.0.0.0
  port: 8080
  static_dir: ./src/xagent/web/static
```

### 环境变量（推荐 `.env`）

实现期启动时 `load_dotenv()` 加载项目根目录 `.env`（已 gitignore）。

| 变量 | 必填 | 用途 |
|------|------|------|
| `LLM_API_KEY` | 真 LLM 时 ✅ | API 密钥 |
| `BASE_URL` | 否 | 兼容接口根地址；GLM 等必填，OpenAI 官方可留空 |
| `BASE_MODEL` | 真 LLM 时 ✅ | 模型名，如 `glm-5.1`、`gpt-4o` |
| `XAGENT_DATA_LAKE` | 否 | 覆盖 `storage.data_lake_path` |
| `CUDA_VISIBLE_DEVICES` | 否 | 默认 `0` |

**`.env` 示例**（见仓库根 `.env.example`）：

```bash
LLM_API_KEY=sk-your-key-here
BASE_URL=https://open.bigmodel.cn/api/paas/v4/
BASE_MODEL=glm-5.1
```

引号可选：`LLM_API_KEY="sk-..."` 与无引号等价。  
**勿**把真实 Key 写入 `config.yaml` 或提交 Git。

`config.yaml` 模板：`config.yaml.example`（`cp config.yaml.example config.yaml`）。

### OpenAI 官方 API

```bash
LLM_API_KEY=sk-...
BASE_URL=
BASE_MODEL=gpt-4o
```

### 兼容说明（实现 `llm_client` 时）

- HTTP 客户端应对齐 **OpenAI SDK** 的 `base_url` + `api_key` + `model` 参数。
- `BASE_URL` 需含版本前缀（如智谱常带 `/v4/`），以厂商文档为准。

## 2. 启动顺序

```text
1. 初始化 M10 目录结构
      └─ scripts/init_data_lake.sh（实现期）

2. 启动 M12 指标导出（可选独立进程或嵌入主进程）

3. 启动 M7 Task Runner（常驻）
      └─ 消费队列，调用 M8

4. 启动 M11 Workflow Engine（常驻）
      └─ 轮询 project states，驱动 M1–M6

5. 启动 Web：FastAPI + uvicorn
      └─ 静态 SPA，反向代理 API
```

### 单进程合并模式（开发用）

实现期可提供 `python -m xagent.main --all`，内部线程：

- Thread-1: M7 runner
- Thread-2: M11 workflow
- Main: FastAPI

**生产单机仍推荐 M7/M11 独立进程**，避免训练阻塞 API。

## 3. 进程与端口

| 进程 | 默认端口 | 说明 |
|------|----------|------|
| Web/API | 8080 | 用户入口 |
| Prometheus | 9090 | `/metrics` |
| M9 推理服务 | 9000+ | 按 experiment 动态分配 |

## 4. 初始化目录结构

```text
VERSION
environments/xagent-sandbox/
  environment.yml
  conda-lock.yml
data_lake/
  projects/
  optuna_studies/
model_registry/
  production/
  candidates/
logs/
  {date}/
```

由 M10 `ExperimentStore.__init__` 或启动脚本 `ensure_dirs()` 创建。

## 5. 健康检查

| 端点 | 检查项 |
|------|--------|
| `GET /health` | API 存活 |
| `GET /health/deep` | M7 队列、GPU、data_lake 可写、LLM 可达（可选） |

## 6. 优雅停机

1. M11 停止派发新实验，等待当前步完成
2. M7 不再 dequeue；运行中 M8 收到 SIGTERM → 记录 `failed_error`
3. Web 停止接受新上传
4. 刷新 M10 缓冲区（如有 batch write）

## 7. 配置与模块映射

| 配置块 | 主要消费者 |
|--------|------------|
| `embedding.*`, `faiss.*` | M5a, M6c, M10 |
| `llm.*`（`LLM_API_KEY` / `BASE_URL` / `BASE_MODEL`） | M1a, M1c, M2, M3, M5a, M5b, M6c |
| `storage.*` | M10, M9, M6b |
| `execution.*` | M7, M8 |
| `search.*` | M6, M5a, M11 |
| `security.*` | M12, M4 后置检查 |
