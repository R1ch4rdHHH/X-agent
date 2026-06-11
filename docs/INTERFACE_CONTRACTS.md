# 关键接口契约

> 实现阶段：各模块在 `src/shared/` 定义类型，本文件为规范源。初期可用同进程函数调用，后期可拆 HTTP/gRPC。

## 1. 核心 Python API（逻辑签名）

```python
# ─── M1 ───
def create_project(
    conversation_history: list[dict],
    dataset_path: str,
) -> str:
    """返回 project_id"""

def run_data_probe(project_id: str, dataset_path: str) -> dict:
    """M1b → Data Diagnostic Report"""

def generate_task_spec(project_id: str) -> dict:
    """M1c → Task Spec dict，并持久化 YAML"""

# ─── M2 ───
def analyze_problem(
    task_spec: dict,
    data_sample: "pd.DataFrame",
) -> dict:
    """→ Initial Search Manifest"""

# ─── M6 + M3 ───
def get_next_directive(project_id: str) -> "SearchDirective":
    """M6 聚合入口"""

def generate_architectures(
    directive: "SearchDirective",
) -> list["ArchitectureDSL"]:
    """M3"""

# ─── M4（仅 NN，ADR-010）───
def compile_and_validate(
    dsl: "ArchitectureDSL",
    task_spec: dict,
    output_dir: str,
) -> str:
    """返回 code_bundle_path；失败抛 CompileError"""

# ─── M7 ───
def enqueue_experiment(
    project_id: str,
    *,
    runner_type: str,  # "nn" | "ml"
    code_bundle_path: str | None = None,
    dsl_yaml: str | None = None,
    ml_runner: str | None = None,
    ml_config_json: dict | None = None,
    params_json: dict | None = None,
    priority: int = 0,
) -> str:
    """返回 experiment_id；runner_type=ml 时 code_bundle_path/dsl_yaml 为空"""

# ─── M8（由 M7 调用）───
def execute_experiment(
    task: "Task",
    task_spec: dict,
) -> "ExperimentArtifact":

# ─── M5 ───
def generate_modeling_insights(project_id: str) -> list[str]:
    """M5a"""

def challenge_task(project_id: str) -> "TaskChallengeReport":
    """M5b"""

# ─── M9 ───
def register_model(
    experiment_id: str,
    loop_kind: str = "experiment",
) -> None:
    """复制 model_bundle/；校验 requirements.txt（ADR-012）"""

def promote_to_production(experiment_id: str) -> str:
    """返回 deployment_url；production 须含完整 model_bundle"""

# ─── M10 ───
# 见 modules/M10_metadata_lake.md — ExperimentStore / InsightStore

# ─── M11 ───
def advance_workflow(project_id: str) -> "ProjectState":
    """单步推进；后台循环重复调用"""

def get_project_state(project_id: str) -> "ProjectState"
```

## 2. 核心数据类型（概念模型）

### SearchDirective

完整 YAML 见 [schemas/search_directive.schema.md](schemas/search_directive.schema.md)。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| directive_id | int | ✅ | 单调递增 |
| action | enum | ✅ | `generate_initial` \| `generate_variants` \| `mutate` |
| target | enum | ✅ | MVP 固定 `nn`（M3 不处理 ml） |
| strategy | str | | 如 `topological_mutation` |
| mutation_focus | str | | mutate 时来自 M6c |
| base_experiment | str \| null | | variants/mutate 时指向 M10 |
| count | int | ✅ | 架构数量 |
| constraints | dict | | `must_include`, `max_params`, `max_nodes` |
| hyperparams | dict | | M6b → M4 训练模板 |
| rationale | str | ✅ | 审计 |
| proposal_brief | str | | UI 摘要 |
| **model_config** | object | | v2：`model_config/v1`，见 [MODEL_CODING_FIELDS.md](schemas/MODEL_CODING_FIELDS.md) |
| **coding_brief** | str | | 编码通道自然语言意图 |

### review_search_guidance.json（v2 扩展）

| 字段 | 说明 |
|------|------|
| model_config | 下一轮结构/评估配置（主路径） |
| coding_brief | LLM 编码意图 |
| hyperparams | **仅** lr/batch 等训练超参 |

完整字段见 [schemas/MODEL_CODING_FIELDS.md](schemas/MODEL_CODING_FIELDS.md)。

### ArchitectureDSL

见 [schemas/architecture_dsl.schema.md](schemas/architecture_dsl.schema.md)。

### ExperimentArtifact

| 字段 | 说明 |
|------|------|
| experiment_id | |
| metrics | dict，含 `primary_score`, `final_cost`, ... |
| model_path | `.pt` |
| logs_path | stdout 合并 |
| gpu_peak_memory_mb | float |
| execution_time_sec | float |
| status | succeeded / failed_* |

### TaskChallengeReport

```json
{
  "challenges": [
    {
      "severity": "high|medium|low",
      "description": "string",
      "suggestion": "string"
    }
  ],
  "auto_fixable": false,
  "proposed_spec_delta": {}
}
```

## 3. REST API 草案（Web 层）

| Method | Path | 说明 |
|--------|------|------|
| POST | `/api/projects` | 创建项目 + 上传 |
| POST | `/api/projects/{id}/chat` | M1a 对话轮次 |
| POST | `/api/projects/{id}/finalize-spec` | 触发 M1b+M1c |
| GET | `/api/projects/{id}/task_spec` | |
| PUT | `/api/projects/{id}/task_spec` | 用户手动调整 |
| GET | `/api/projects/{id}/experiments` | 分页列表 |
| GET | `/api/projects/{id}/experiments/{eid}` | 详情 + metrics |
| POST | `/api/projects/{id}/run-search` | 启动/恢复 M11 |
| POST | `/api/projects/{id}/challenge` | 手动 M5b |
| POST | `/api/experiments/{eid}/deploy` | M9 |

## 4. 模块间依赖规则

- **允许**：任意模块 → M10 stores；M11 → 所有业务模块编排入口
- **禁止**：M3 → M8 直接调用；M4 → M7 绕过校验
- **LLM 调用**：统一经 `src/shared/llm_client.py`（实现期），便于 mock 与计费统计

## 5. 错误码约定

| Code | 场景 | 消费者 |
|------|------|--------|
| `COMPILE_ERROR` | M4 py_compile / dry_run | M6c |
| `AST_SECURITY_VIOLATION` | M12 | M6c |
| `SANDBOX_TIMEOUT` | M8 | M7 重试 |
| `SANDBOX_OOM` | M8 | M6d 缩空间 |
| `BUNDLE_INCOMPLETE` | M8/M9 | 缺 requirements 或 environment.lock |
| `DSL_INVALID` | M3 Pydantic | M6 重试 M3 |
| `TASK_SPEC_INCOMPLETE` | M1c | M11 保持 TASK_DEFINE |

## 6. 事件钩子（M12 / M11）

| 事件名 | 载荷 | 订阅方 |
|--------|------|--------|
| `experiment.completed` | experiment_id, metrics | M6, M5a, M11 |
| `experiment.failed` | experiment_id, error_class | M6c |
| `directive.issued` | SearchDirective | 日志 |
| `task.challenged` | TaskChallengeReport | Web 推送 |

实现期可用内存 pub/sub 或 JSON 行追加到 `data_lake/.../events.parquet`。
