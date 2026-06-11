# M8 训练与评估沙箱

## 职责

在隔离环境中执行实验，采集指标与产物，处理超时/OOM。支持两种运行器（ADR-010）。

## 运行器分支

| runner_type | 入口 | 工作目录 |
|-------------|------|----------|
| `nn` | `{code_bundle}/train.py` | code_bundle |
| `ml` | `src/runners/{ml_runner}.py`（如 `train_xgboost.py`） | 项目根或 runners 目录 |

二者均传入：`--project_id`、`--experiment_id`、`--task_spec`、`--data_path`、`--config_json`（ML 超参）。

## 执行方式（NN）

```python
subprocess.Popen(
    ["conda", "run", "-n", env, "python", "train.py"],
    cwd=code_bundle_path,
    ...
)
```

## 执行方式（ML，方案 B）

```python
subprocess.Popen(
    ["conda", "run", "-n", env, "python", "src/runners/train_xgboost.py", ...],
    ...
)
```

- 默认 **CPU**，可不占用 GPU 队列槽（见 `config.execution.ml_allow_cpu_while_gpu_busy`）
- 产物：`model.pkl` 或 `model.json` + 同一套 `metrics.json` 格式

Docker 模式：NN 可 `--gpus`；ML 容器通常无 GPU。

## 隔离要求

| 项 | 要求 |
|----|------|
| 文件系统 | 仅 bundle + 数据集只读挂载 |
| 网络 | 禁止（除日志回传无网络需求） |
| 时间 | `max_task_timeout_seconds` 后 kill |
| 资源 | 记录峰值 GPU 显存 |

## 指标解析

- 正则扫描 stdout：`eval/cost:\s*([\d.]+)` 等
- 训练结束写 `metrics.json`：

```json
{
  "primary_score": 0.82,
  "final_cost": 234.5,
  "best_epoch": 23,
  "confusion_matrix": [[...]],
  "aux_metrics": {}
}
```

**代价函数**：从 Task Spec `cost_function_definition` 在沙箱内受控执行（与 M4 生成代码一致）。

## 产物

```text
data_lake/projects/{id}/artifacts/{experiment_id}/
  model_bundle/                    # ADR-012 统一交付目录
    model.pt | model.pkl
    requirements.txt               # 必填：pip freeze 固定版本
    environment.lock.json
    manifest.json
  logs.txt
  metrics.json
  resource.json
```

训练 **succeeded** 后 M8 必须组装 `model_bundle/`（见 [schemas/model_bundle.schema.md](../schemas/model_bundle.schema.md)）；缺 `requirements.txt` 视为失败 `failed_error`（`BUNDLE_INCOMPLETE`）。

**环境**：仅使用 X-agent 仓库内 `environments/xagent-sandbox`，禁止挂载或 import 仓库外项目代码。

## 状态映射

| 情况 | status |
|------|--------|
| 正常结束 | succeeded |
| 超时/kill | failed_error |
| OOM 关键词 | failed_oom |
| 非零退出码 | failed_error |

## 接口

`execute_experiment(task: Task, task_spec: dict) -> ExperimentArtifact`

## 测试要点

- `--dry_run` 脚本 5s 内完成
- 故意 sleep → 超时
- 故意分配大 tensor → OOM（可选）

## 依赖

- M1 task_spec, M7 调用方, M10 写入
