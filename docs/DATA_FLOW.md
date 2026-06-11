# 端到端数据流

## 1. 总览序列图

```mermaid
sequenceDiagram
  participant U as User/Web
  participant M1 as M1 Task Def
  participant M2 as M2 Meta
  participant M6 as M6 Search
  participant M3 as M3 Arch
  participant M4 as M4 Code
  participant M7 as M7 Dispatch
  participant M8 as M8 Sandbox
  participant M10 as M10 Lake
  participant M5a as M5a Reflect
  participant M5b as M5b Task Reflect
  participant M11 as M11 Workflow

  U->>M1: 对话 + 上传数据集
  M1->>M10: task_spec.yaml, diagnostic.json
  M11->>M2: 状态 BASELINING/SEARCHING
  M2->>M10: initial_search_manifest.yaml
  loop 内层搜索
    M11->>M6: get_next_directive
    M6->>M3: SearchDirective
    M3->>M4: ArchitectureDSL[]
    M4->>M7: code_bundle_path
    M7->>M8: execute (GPU)
    M8->>M10: experiment row + artifacts
    M10->>M5a: 每5实验
    M5a->>M10: insights.parquet
  end
  alt 外层检查点
    M11->>M5b: challenge_task
    M5b->>U: TaskChallengeReport
    M5b->>M1: auto_fix → M1c
  end
```

## 2. 阶段与数据产物

### Phase 0：项目初始化

| 步骤 | 输入 | 处理 | 输出路径 |
|------|------|------|----------|
| 创建项目 | `conversation_history`, `dataset_path` | 分配 `project_id`，建目录 | `data_lake/projects/{id}/` |
| M1a | 用户消息 | LLM 引导 | `business_intent.json` |
| M1b | CSV/Excel | Pandas 探针 | `data_diagnostic.json` |
| M1c | 上述两者 | CoT 推理 | `task_spec.yaml` (versioned) |

### Phase 1：元分析

| 步骤 | 输入 | 输出 |
|------|------|------|
| M2 | `task_spec.yaml`, 前 5 行样本 | `initial_search_manifest.yaml` |

Manifest 含 `type: ml` 与 `type: nn` 基线（ADR-010）：

- **ML**：M7 `runner_type=ml` → M8 `src/runners/train_xgboost.py`（无 M3/M4）
- **NN**：M3 → M4 → M7 `runner_type=nn` → M8 bundle

`BASELINING` 阶段对 manifest 中每条 baseline 各 enqueue 一次；完成后进入 `SEARCHING`，M6 再发 `generate_initial` 搜索指令。

### Phase 2：内层 Agent Loop（Search Round）

> 详细设计见 [`AGENT_SEARCH_LOOP.md`](AGENT_SEARCH_LOOP.md)。

每轮顺序：

1. **Reflector（前置，可选）**：距上次反思 ≥ N 个终态实验 → M5a 写 insights  
2. **Proposer**：M6 `get_next_directive`（读 FAISS insights + M6a 快照）→ `SearchDirective`  
3. **Modifier**：M3 生成/变异 DSL（prompt 含 insights）→ M4 编译 `code_bundle`  
4. **Executor**：M7→M8→M10  
5. **Reflector（后置）**：`reflect_on_round` → insights 回流下一轮 Proposer/Modifier  
6. 持久化 `search_rounds.jsonl` 一行

`POST .../run-search` 语义 = 执行一轮 Agent Loop（实现期由 `AgentLoopRunner.run_one_round` 统一编排）。

### Phase 2b：内层单次迭代（以 NN 搜索为主，实现对照）

| 序号 | 模块 | 关键字段传递 |
|------|------|----------------|
| 1 | M6 | 读 M10 实验 → `SearchDirective` |
| 2 | M3 | `directive.action`, `base_dsl`, `constraints`, `count`（仅 NN） |
| 3 | M4 | DSL → `code_bundle/{exp_id}/` |
| 4 | M7 | `enqueue(..., runner_type=nn)` → `experiment_id`, `status=queued` |
| 5 | M8 | 读 Task Spec `cost_function_definition` → `metrics.json` |
| 6 | M10 | `append_experiment` 当日分区 |
| 7 | M5a | （可选）`experiment_count % 5 == 0` |

### Phase 3：外层任务验证

| 触发 | M5b 输入 | 输出 |
|------|----------|------|
| 基线完成 | 全部 baseline 实验 | `task_challenge_{ts}.json` |
| 停滞 10 轮 | 近期 metrics + 混淆矩阵摘要 | 同上 |
| 手动 | 用户 API | 同上 |

`auto_fixable=true` 时：M1c 增量写 `task_spec.yaml`（版本 +1），M11 → `TASK_REVISE` → `SEARCHING`。

## 3. SearchDirective 流转

```yaml
# 由 M6 产出，M3 消费
directive_id: 24
action: generate_variants        # generate_initial | generate_variants | mutate
strategy: topological_mutation
base_experiment: exp_012         # 可选，指向 M10 中 dsl_yaml
count: 3
constraints:
  must_include: ["BatchNorm"]
  max_params: 5000000
rationale: "..."
```

M3 若 `base_experiment` 非空：从 M10 加载 `dsl_yaml` 作为 `base_dsl`。

## 4. Experiment 生命周期

```
queued → running → succeeded
                 → failed_error
                 → failed_oom
```

| 状态 | 写入方 | M6 行为 |
|------|--------|---------|
| queued | M7 | 等待 |
| running | M7 | 不占 BO trial |
| succeeded | M8 | `tell` Optuna objective |
| failed_* | M8 | M6c 失败分析，可能提升重试 priority |

## 5. M11 状态与数据流耦合

| ProjectState | 激活模块 | 退出条件 |
|--------------|----------|----------|
| INIT | — | 项目创建 |
| TASK_DEFINE | M1a→b→c | `task_spec.yaml` 存在 |
| BASELINING | M2→内层(仅 baselines) | manifest 中 baselines 全部完成 |
| SEARCHING | 完整内层环 | 预算耗尽或 FINAL_EVAL 触发 |
| TASK_REVIEW | M5b | 报告生成 |
| TASK_REVISE | M1c | 新 spec 版本 |
| OPTIMIZING | 内层（利用为主） | M6 判定接近收敛 |
| FINAL_EVAL | M8 _holdout | 指标达标或人工确认 |
| COMPLETED | M9 可选 deploy | — |

## 6. 前端读取路径

| UI 面板 | 数据源 |
|---------|--------|
| Task Spec 编辑 | `GET /projects/{id}/task_spec` |
| 实验列表 | M10 `get_experiments` |
| 指标曲线 | `artifacts/{exp_id}/metrics.json` + 日志解析 |
| 架构图 | `dsl_yaml` → 前端图形化（或静态 Graphviz） |
| 部署 | M9 `promote_to_production` 返回 URL |

## 7. 失败与重试数据流

```
M4 compile fail → 不进入 M7，记录到 experiment(status=failed_error, error_log=compile)
M8 timeout      → failed_error，M7 可选 re-enqueue(priority+1)
M8 OOM          → failed_oom，M6d 约束 max_params 下调
M12 AST block   → 同 compile fail，通知 M6c
```

## 8. 运行环境与模型包（ADR-012）

- X-agent **完全独立**，不依赖、不挂载仓库外项目（原 OQ-4 已关闭）。
- 沙箱环境定义于 `environments/xagent-sandbox/`（Conda export / Docker image spec）。
- 每次实验成功 → `artifacts/{experiment_id}/model_bundle/` 含权重 + **`requirements.txt`** + `environment.lock.json` + `manifest.json`。
- Loop/任务最终产出（best 实验、晋升生产）→ `model_registry/.../model_bundle/` 同样**必须**带 `requirements.txt`。

详见 [schemas/model_bundle.schema.md](schemas/model_bundle.schema.md)。
