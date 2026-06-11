# M7 任务派发中心

## 职责

持久 **Task Runner**：管理实验队列，串行调度 GPU，派发 M8 并跟踪生命周期。

## Task 数据结构

```python
@dataclass
class Task:
    id: str
    experiment_id: str
    project_id: str
    runner_type: str       # "nn" | "ml"  (ADR-010)
    code_bundle_path: str | None   # runner_type=nn 时必填
    ml_runner: str | None          # 如 "train_xgboost"，映射 src/runners/
    ml_config_json: str | None     # manifest baseline.config 序列化
    priority: int
    status: str  # queued | running | done | failed
    retry_count: int = 0
```

## 队列实现

| 模式 | 说明 |
|------|------|
| 首期 | `queue.PriorityQueue` 内存 + 可选 pickle 持久化 |
| 可选 | Redis（多进程部署时） |

**优先级**：数值越大越先执行；失败重试 `priority += 10`。

## 调度逻辑

```text
loop:
  if not gpu_idle(): sleep
  task = dequeue()
  update M10 status=running
  artifact = M8.execute_experiment(task=task, task_spec=...)
  # M8 内按 task.runner_type 分支：nn → bundle；ml → 独立脚本
  update M10 + M7 status
  emit experiment.completed / failed
```

**GPU 空闲**：`nvidia-smi` 解析利用率 < `execution.gpu_util_threshold`。

## 接口

- `enqueue_experiment(..., runner_type="nn", code_bundle_path=...) -> experiment_id`
- `enqueue_ml_baseline(..., ml_runner, ml_config_json) -> experiment_id` — 或统一 enqueue 带 `runner_type`
- `dequeue() -> Task | None`
- `update_status(task_id, status)`
- `get_queue_depth() -> int` — M12 指标

## 进程模型

- 独立进程：`python -m xagent.m7_runner`
- 单消费者，与 `gpu_count: 1` 一致

## 测试要点

- Mock M8 + Mock GPU → 顺序执行 3 任务
- 失败重试优先级提升

## 依赖

- M8, M10, M12（指标）
