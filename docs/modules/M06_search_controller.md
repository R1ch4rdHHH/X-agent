# M6 搜索策略控制器

## 职责

融合 **M6a 状态**、**M6b 贝叶斯**、**M6c LLM 语义**、**M6d 仲裁**，输出唯一 `SearchDirective`。

## M6a 状态管理器

### 内存状态

| 字段 | 说明 |
|------|------|
| experiments | 近期 ExperimentSummary 列表 |
| best_experiment_id | |
| performance_trend | 滑动窗口均值 |
| budget_used / budget_total | |
| failed_experiments | 分类计数 |

### 持久化

- 运行时从 M10 `get_experiments` 重建
- 可选 checkpoint：`search_state.json`（非必须，Parquet 为准）

### 接口

`get_snapshot(project_id) -> dict`

---

## M6b 贝叶斯代理

- **库**：Optuna
- **Study**：每项目一个，`storage/data_lake/optuna_studies/{project_id}.db`
- **搜索空间**：M2 `search_space_suggestions` + DSL 数值维（层数、channels、lr）
- **Objective**：Task Spec `primary_metric`（从 experiment metrics 解析）
- **接口**：`suggest_hyperparams(project_id, base_dsl) -> dict`
- **回调**：实验成功后 `study.tell(trial, value)`

---

## M6c LLM 推理

### 输入

- M6a snapshot
- M6b 上一轮建议（可选）
- **FAISS 相似洞察**（ADR-011）：`InsightStore.search_similar_insights(project_id, query_embedding, top_k=3)`；`query_embedding` 由当前 snapshot 文本嵌入
- 辅以 `get_insights(top_k=5)` 作时间序兜底（与 FAISS 结果去重合并）
- 失败实验 error 摘要

### 输出 Semantic Advice

```yaml
reasoning: "残差连接是关键成功因子"
suggested_action: mutate
mutation_focus: add_skip_connections
exploration_exploitation_ratio: "60:40"
failure_recovery: null  # 或具体建议
```

---

## M6d 决策仲裁器

### 规则（优先级序）

1. `failed_rate > 0.4` → 采用 M6c.failure_recovery，action 可能 `generate_initial`
2. `budget_remaining < 20%` → action 偏向 `mutate` + M6b top trial
3. `stagnation_rounds >= 10` → 提高探索比例，constraints 放宽
4. 默认：按 `exploration_exploitation_ratio` 合并
   - 探索：M6c 的 mutation_focus + count↑
   - 利用：M6b hyperparams + base_experiment=best

### 输出

完整 `SearchDirective`（见 INTERFACE_CONTRACTS）

## 聚合接口

`get_next_directive(project_id) -> SearchDirective`

## 测试要点

- 空实验历史 → `generate_initial`
- Mock BO + Mock LLM → 仲裁结果符合规则 1/2
- budget 用尽 → 抛 `SearchBudgetExhausted` 供 M11 转 `FINAL_EVAL`

## 依赖

- M10（含 FAISS `search_similar_insights`，ADR-011）, M5a, M2 manifest, Optuna, `config.embedding`
