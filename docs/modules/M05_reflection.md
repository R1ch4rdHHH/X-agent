# M5 反思与经验积累

## M5a 建模反思（内层）

### 触发

- 每完成 **5** 个实验（`search.insight_every_n_experiments`）
- 或 M6 显式请求（失败模式分析）

### 输入

- M10：`get_latest_experiments(n=20)`
- 高分 vs 低分实验的 `dsl_yaml`, `metrics_json`, 训练曲线摘要（从 logs 解析）

### 处理

LLM 对比分析，输出 1～3 条自然语言洞察。

### 输出

- 写入 `insights.parquet`（`source=modeling_reflection`）
- **必填** `embedding` 向量（ADR-011）：`append_insight` 时由 `config.embedding` 指定模型生成，并触发 M10 FAISS 索引重建

**示例洞察**：「使用 BatchNorm 的架构收敛更快，最终 loss 平均低 0.2」

### 接口

`generate_modeling_insights(project_id) -> list[str]`

---

## M5b 任务反思（外层）

### 触发

| 条件 | 检测方 |
|------|--------|
| 基线全部完成 | M11 `BASELINING` 结束 |
| 性能停滞 ≥10 轮 | M6a `performance_trend` |
| 失败率过高 | M6a |
| 用户手动 | API |

### 输入

- 原始 + 当前 Task Spec
- 实验集聚合：混淆矩阵、特征重要性（若 ML 基线产出）、代价分解

### 输出：TaskChallengeReport

```json
{
  "challenges": [
    {
      "severity": "high",
      "description": "自定义代价函数导致模型倾向预测正类",
      "suggestion": "建议增加最大假阳性率约束"
    }
  ],
  "auto_fixable": false,
  "proposed_spec_delta": {}
}
```

### 自动修正路径

`auto_fixable=true` 且 `proposed_spec_delta` 明确时：

1. 调用 M1 `revise_task_spec`
2. M11 → `TASK_REVISE` → `SEARCHING`
3. M6a 可选重置部分 BO 状态

**典型可自动修复**：剔除泄露列、更正 `target_column`、调整 `positive_label`。

### 接口

`challenge_task(project_id) -> TaskChallengeReport`

### 交互审查（M5b+）

进入 `task_review` 后自动创建 `review_session.json`：

- `GET /api/projects/{id}/review/session` — 对话与修改草案
- `POST /api/projects/{id}/review/chat` — `{ "message": "..." }`，LLM 返回 `reply` + 合并 `draft`
- `POST /api/projects/{id}/review/apply-draft` — 将草案写入 `task_spec`（revise）与 `review_search_guidance.json`（下一轮 Proposer）
- `POST /api/projects/{id}/ack-review` — `{ "apply_draft": true }` 可选先应用草案再进入搜索

草案字段：

- `task_spec_delta` — 部分 Task Spec（指标、training_loss、feature_pipeline 等）
- `search_guidance` — `suggested_action`、`mutation_focus`、`hyperparams`、`proposal_brief` 等

## 存储

见 M10 `InsightStore`；M5b 报告额外存：

`data_lake/projects/{id}/reports/task_challenge_{timestamp}.json`

## 测试要点

- Mock 实验集 → 洞察非空
- `auto_fixable=true` → task_spec 版本递增

## 依赖

- M10, M1c, M6c（消费洞察）, M11
