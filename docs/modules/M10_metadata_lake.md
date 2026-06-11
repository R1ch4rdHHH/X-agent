# M10 元数据湖（Parquet）

## 设计原则

- 无外部数据库；单机 Parquet 分区
- Pandas/Polars 查询；增量按日追加
- 文本洞察存 string 列；**embedding 必填** + 项目级 FAISS（ADR-011）

## 目录布局

```text
data_lake/
  projects/{project_id}/
    task_spec.yaml
    experiments/
      partition_date=2025-05-22/
        experiments.parquet
    insights/
      insights.parquet
    artifacts/{experiment_id}/...
  optuna_studies/
```

## experiments.parquet Schema

| 列 | 类型 | 说明 |
|----|------|------|
| experiment_id | string | |
| project_id | string | |
| created_at | timestamp | |
| dsl_yaml | string | |
| metrics_json | string | JSON 序列化 |
| status | string | queued/running/succeeded/failed_oom/failed_error |
| params_json | string | 超参 + directive_id |
| error_log | string | |
| execution_time_sec | float | |
| gpu_peak_memory_mb | float | |
| primary_score | float | 冗余列便于排序 |
| dsl_embedding | list<float> | 可选 |

## insights.parquet Schema

| 列 | 类型 |
|----|------|
| insight_id | string |
| project_id | string |
| created_at | timestamp |
| text | string |
| embedding | list<float> |
| source | string | modeling_reflection / task_reflection |

## Python API

### ExperimentStore

```python
class ExperimentStore:
    def __init__(self, base_path: str): ...

    def append_experiment(self, project_id: str, experiment: dict) -> None
    def get_experiments(self, project_id: str) -> pd.DataFrame
    def get_latest_experiments(self, project_id: str, n: int = 10) -> pd.DataFrame
    def get_best_experiment(self, project_id: str, metric_col: str = "primary_score") -> dict | None
    def update_experiment_status(self, project_id: str, experiment_id: str, **fields) -> None
```

### InsightStore

```python
class InsightStore:
    def append_insight(self, project_id: str, insight: dict) -> None
    def get_insights(self, project_id: str, top_k: int = 5) -> pd.DataFrame
    def search_similar_insights(self, project_id: str, query_embedding, top_k: int = 3) -> list
```

## 写入策略

- **按日分区**：`append_experiment` 写入当日文件；文件不存在则 create，存在则 `pd.concat` + rewrite（首期）或 fastparquet append
- **一致性**：单写者（M7/M8），无并发写

## FAISS 索引（MVP 必需，ADR-011）

- 每次 `append_insight` 后重建项目级索引（数据量小可全量重建）
- 持久化：`data_lake/projects/{id}/insights/.faiss` + `id_map.json`（insight_id 与 FAISS 行号映射）
- `search_similar_insights`：**必须**实现，供 M6c 调用；无索引时从 parquet 全量构建
- 依赖：`faiss-cpu`；维度由 `config.embedding.dimension` 约束

## 测试要点

- 同日 3 条 append → get_experiments 3 行
- 跨日分区合并读取
- get_best 正确排序
- append 3 条 insight 后 FAISS 检索与最近写入语义相近条目 ranked 靠前

## 依赖

无上游；被 M5/M6/M7/M11/Web 依赖
