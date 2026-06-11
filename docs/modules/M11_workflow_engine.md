# M11 工作流引擎

## 职责

以状态机管理项目全生命周期，轮询并触发 M1～M9 编排逻辑。

## 状态定义

```python
class ProjectState(Enum):
    INIT = "init"
    TASK_DEFINE = "task_define"
    BASELINING = "baselining"
    TASK_REVIEW = "task_review"
    TASK_REVISE = "task_revise"
    SEARCHING = "searching"
    OPTIMIZING = "optimizing"
    FINAL_EVAL = "final_eval"
    COMPLETED = "completed"
    PAUSED = "paused"
```

持久化：`data_lake/projects/{id}/workflow_state.json`

## 状态转移（摘要）

```mermaid
stateDiagram-v2
  [*] --> INIT
  INIT --> TASK_DEFINE: create_project
  TASK_DEFINE --> BASELINING: task_spec ready
  BASELINING --> SEARCHING: baselines done
  BASELINING --> TASK_REVIEW: anomaly
  SEARCHING --> TASK_REVIEW: stagnation_10
  SEARCHING --> OPTIMIZING: near_convergence
  OPTIMIZING --> FINAL_EVAL: budget_low
  TASK_REVIEW --> TASK_REVISE: auto_fixable
  TASK_REVIEW --> SEARCHING: user_ack
  TASK_REVISE --> SEARCHING: spec updated
  FINAL_EVAL --> COMPLETED: pass
  SEARCHING --> PAUSED: user
  PAUSED --> SEARCHING: resume
```

## 后台循环

```python
def workflow_tick(project_id):
    state = get_project_state(project_id)
    match state:
        case TASK_DEFINE:
            if task_spec_exists(): transition(BASELINING)
        case BASELINING:
            for b in manifest.baselines:
                if b.type == "ml":
                    M7.enqueue(runner_type="ml", ml_runner=b.runner, ...)
                else:
                    dsl = M3/M4 from b.dsl
                    M7.enqueue(runner_type="nn", code_bundle_path=...)
            if all_done(): transition(SEARCHING)
        case SEARCHING:
            if should_task_review(): transition(TASK_REVIEW)
            else: run_inner_loop_step()
        case TASK_REVIEW:
            report = challenge_task()
            ...
```

`run_inner_loop_step()`：M6 → M3 → M4 → M7 enqueue（不阻塞等待；下 tick 检查完成实验数）。

**Loop 终点 bundle（ADR-012）**：内层选出 `best_experiment_id` 后调用 M9 `register_model(..., loop_kind=inner_loop_best)`；`FINAL_EVAL`/`COMPLETED` 使用 `loop_kind=task_final`，校验 `model_bundle/requirements.txt`。

## 实现库

- 推荐：`transitions` Machine
- 或轻量自研 `dict` 转移表

## 接口

- `advance_workflow(project_id) -> ProjectState`
- `get_project_state(project_id) -> ProjectState`
- `transition(project_id, to_state, reason: str)`

## 外层检查触发（`should_task_review()`）

| 条件 | 检测 | 转移 |
|------|------|------|
| 基线完成 | BASELINING 全部 terminal | 可选进入 TASK_REVIEW（首轮任务反思）或直进 SEARCHING |
| 停滞 | M6a 连续 10 轮无 primary_score 改进 | SEARCHING/OPTIMIZING → TASK_REVIEW |
| 失败率 | failed / total > 0.4（近期 20 条） | → TASK_REVIEW |
| 用户 | POST `/challenge` | 任意 → TASK_REVIEW |
| M5b 高严重度 | severity=high 且非 auto_fixable | 保持 TASK_REVIEW 直至用户确认 |

内层环在 SEARCHING/OPTIMIZING 运行；外层仅在 TASK_REVIEW / TASK_REVISE。

## 与内层/外层环

| 状态 | 环 |
|------|-----|
| SEARCHING, OPTIMIZING, BASELINING | 内层 |
| TASK_REVIEW, TASK_REVISE | 外层 |

## 测试要点

- 模拟实验完成 → 状态从 BASELINING → SEARCHING
- 停滞 mock → TASK_REVIEW

## 依赖

全部业务模块；M10 读实验进度
