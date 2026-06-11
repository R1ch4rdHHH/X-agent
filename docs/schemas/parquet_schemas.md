# Parquet 与 JSON Schema 索引

## experiments.parquet

| 列名 | PyArrow 类型 | 空值 | 说明 |
|------|--------------|------|------|
| experiment_id | string | 否 | UUID |
| runner_type | string | 否 | `nn` \| `ml`（ADR-010） |
| project_id | string | 否 | |
| created_at | timestamp[us, tz=UTC] | 否 | |
| directive_id | int64 | 是 | 关联 M6 |
| dsl_yaml | string | 是 | ML 基线可为空 |
| metrics_json | string | 是 | 运行成功后填充 |
| status | string | 否 | 见下表 |
| params_json | string | 是 | |
| error_log | string | 是 | |
| execution_time_sec | float64 | 是 | |
| gpu_peak_memory_mb | float64 | 是 | |
| primary_score | float64 | 是 | 冗余，排序用 |
| task_spec_version | int32 | 是 | |
| dsl_embedding | list<item: float32>> | 是 | 可选 |

### status 枚举

`queued`, `running`, `succeeded`, `failed_oom`, `failed_error`

## insights.parquet

| 列名 | 类型 | 说明 |
|------|------|------|
| insight_id | string | |
| project_id | string | |
| created_at | timestamp | |
| text | string | |
| embedding | list<float32> | **否（MVP 必填，ADR-011）** |
| source | string | `modeling_reflection` \| `task_reflection` |
| related_experiment_ids | string | JSON 数组字符串（可选） |

## 分区约定

- 路径：`experiments/partition_date=YYYY-MM-DD/experiments.parquet`
- 读取：`pd.read_parquet(project/experiments)` 递归或 polars scan

## 相关 JSON 文件（非 Parquet）

| 文件 | Schema 文档 |
|------|-------------|
| business_intent.json | M01 模块文档 |
| data_diagnostic.json | M01 模块文档 |
| task_spec.yaml | [task_spec.schema.md](task_spec.schema.md) |
| initial_search_manifest.yaml | M02 模块文档 |
| task_challenge_*.json | M05 模块文档 |
| metrics.json (artifact) | M08 模块文档 |

## metrics_json 内部结构（序列化前）

```json
{
  "primary_score": 0.82,
  "final_cost": 234.5,
  "best_epoch": 23,
  "aux": {}
}
```

## M6a 状态重建（从 experiments.parquet）

不单独存 checkpoint 时，M6a 启动时按下表重建：

| M6a 字段 | 算法 |
|----------|------|
| `experiments` | `get_experiments` 按 `created_at` desc，取最近 50 条 |
| `best_experiment_id` | `status=succeeded` 且 `primary_score` 最大（同 metric 方向由 task_spec 约定） |
| `performance_trend` | 最近 10 条 succeeded 的 `primary_score` 滑动平均 |
| `budget_used` | 终态实验数（succeeded + failed_*） |
| `budget_total` | `config.search.budget_total` |
| `failed_experiments` | `{failed_error: n1, failed_oom: n2, ...}` |

`params_json` 建议结构：`{"directive_id": 24, "hyperparams": {...}}`。

## 写入顺序（避免不一致）

1. M7 enqueue → `status=queued`
2. M7 start → `running`
3. M8 完成 → 写 artifacts → `append_experiment` 或 `update` 为 succeeded + metrics
