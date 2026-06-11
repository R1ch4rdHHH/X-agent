# M0 评审报告 — PLAN.md §8 检查清单

**评审日期**：2025-05-22（规划 v0.1）  
**结论**：6 项中 **5 项通过**，**1 项有条件通过**（Parquet→M6a，已补重建规则）。  
**M0 状态**：可进入组 A 实现（建议实现前阅读本文「遗留动作」）。

---

## 1. Task Spec：`cost_function_definition` 与 `constraints`

| 项 | 结论 |
|----|------|
| `cost_function_definition` | ✅ 已定义（`task_spec.schema.md`）；`primary_metric=custom_cost` 时必填 |
| `constraints` | ✅ 已定义：`max_training_minutes`、`max_model_params`、`forbidden_features`、`max_false_positive_rate`、`explainability` |
| M1/M8 契约 | ✅ stdout `eval/primary`、`eval/cost`；M8 写入 `primary_score` |
| 版本 | ✅ `version` + `task_spec_versions/` + Parquet `task_spec_version` |

**遗留（实现期，非阻塞）**：

- `primary_metric` 为 `auc`/`f1` 时，`cost_function_definition` 可省略；须在 M1c 提示词中二选一逻辑写死。
- `constraints` 与 M1b `leakage_risks` 对齐校验放在 M1c 或 M11 `TASK_DEFINE` 出口。

**动作**：无文档阻塞；组 A 实现 JSON Schema 校验器时按 `task_spec.schema.md` 生成。

---

## 2. SearchDirective：是否足够驱动 M3 全部 action

| action | M3 所需输入 | 契约是否覆盖 |
|--------|-------------|--------------|
| `generate_initial` | count, constraints, M2 manifest / nn_input_schema | ✅ count, constraints；manifest 由 workflow 上下文注入 |
| `generate_variants` | base_experiment → dsl_yaml | ✅ `base_experiment` |
| `mutate` | base + strategy + mutation 语义 | ⚠️ 原缺 `mutation_focus`；**已补入** `INTERFACE_CONTRACTS` + `search_directive.schema.md` |

**澄清**：

- M3 **仅服务 NN**；`generate_initial` 在 `SEARCHING` 阶段不替代 BASELINING 的 ML 基线（ADR-010）。
- `hyperparams` 传给 M4 训练模板，不传给 M3 DSL 生成。
- DATA_FLOW 示例曾写 `generate_arch_variants`，**已统一为** `generate_variants`。

**动作**：✅ 规格已补齐。

---

## 3. M11 状态与内层/外层触发点对齐

| 触发条件 | 文档来源 | M11 状态/转移 |
|----------|----------|---------------|
| task_spec 就绪 | DATA_FLOW | TASK_DEFINE → BASELINING ✅ |
| 基线全部完成 | M11 BASELINING | → SEARCHING ✅ |
| 基线异常 | M11 | BASELINING → TASK_REVIEW ✅ |
| 停滞 ≥10 轮 | M5b/M6a/config | SEARCHING → TASK_REVIEW ✅（见 M11 触发表） |
| 失败率过高 | M6d | SEARCHING → TASK_REVIEW ✅ |
| 用户手动 M5b | API | → TASK_REVIEW ✅ |
| auto_fixable | M5b | TASK_REVIEW → TASK_REVISE → SEARCHING ✅ |
| 预算耗尽 | M6/SEARCHING | → FINAL_EVAL / OPTIMIZING → FINAL_EVAL ✅ |
| 内层 best bundle | ADR-012 | SEARCHING/OPTIMIZING 内调 M9 ✅ |

**遗留**：

- `PAUSED` 与 `COMPLETED` 无自动回退，符合预期。
- `should_task_review()` 判定逻辑见 `M11_workflow_engine.md` 新增表。

**动作**：✅ 已补 M11 触发对照表。

---

## 4. Parquet 列能否重建 M6a 完整状态

| M6a 字段 | Parquet/推导来源 | 结论 |
|----------|------------------|------|
| experiments | 全表按 `created_at` 取最近 N | ✅ |
| best_experiment_id | `argmax(primary_score)` 且 status=succeeded | ✅ |
| performance_trend | 最近 W 条 succeeded 的 `primary_score` 滑动均值 | ✅ 推导 |
| budget_used | `count(*)` 或 `count(status in terminal)` | ✅ 推导 |
| budget_total | `config.search.budget_total` | ✅ 非 Parquet |
| failed_experiments | `groupby(status)` failed_* | ✅ |

**有条件通过**：无需新增列即可重建；`params_json` 应含 `directive_id` 便于审计（已在 schema 说明）。

**动作**：✅ `parquet_schemas.md` 已增「M6a 重建」专节。

---

## 5. model_bundle：`requirements` + `environment.lock`（ADR-012）

| 项 | 结论 |
|----|------|
| 单次实验成功 | M8 组装 `model_bundle/`，必填三件套 ✅ |
| loop 终点 | M11→M9 `inner_loop_best` / `task_final` ✅ |
| 校验 | M12 `BUNDLE_INCOMPLETE` ✅ |
| 独立环境 | `environments/xagent-sandbox`，禁止外部挂载 ✅ |

**动作**：无。

---

## 6. M4 NODE_MAP：首期 tabular + 简单 MLP/CNN

| 场景 | 节点类型 | 结论 |
|------|----------|------|
| Tabular MLP | Linear, BatchNorm1d, ReLU, Dropout, Flatten | ✅ `architecture_dsl` + **NODE_MAP MVP 表** |
| 简单 CNN | Conv2d, BatchNorm2d, ReLU, MaxPool2d, AdaptiveAvgPool2d, Flatten, Linear | ✅ 已列入 `node_map_mvp.schema.md` |
| Embedding | 高基数 | 🔶 标为 P1，非 MVP 阻塞 |

**原缺口**：M04 模块表缺 `BatchNorm1d`、`MaxPool2d`，与 DSL 白名单不一致。**已补** 独立 NODE_MAP 文档。

**动作**：✅ 见 `schemas/node_map_mvp.schema.md`。

---

## M0 关闭条件核对

| PLAN.md M0 项 | 状态 |
|---------------|------|
| 文档集建立 | ✅ |
| 技术评审（本节） | ✅ |
| LLM Provider 与密钥 | ✅ 使用 `.env`：`LLM_API_KEY`、`BASE_URL`、`BASE_MODEL`（见 `.env.example`）；组 A 可 Mock |

---

## 遗留动作（组 A 起）

1. 实现 `src/shared/schemas/` 由 `docs/schemas/*.md` 生成或手写 Pydantic。
2. LLM/embedding API Key 仅环境变量，不入库。
3. 首期可不实现 `dsl_embedding` 列（Parquet 可选），FAISS 仅 insight embedding（ADR-011）。

---

## 修订记录

| 文件 | 变更 |
|------|------|
| `INTERFACE_CONTRACTS.md` | SearchDirective 字段补全 |
| `search_directive.schema.md` | 新建 |
| `parquet_schemas.md` | M6a 重建 |
| `M11_workflow_engine.md` | 外层触发表 |
| `node_map_mvp.schema.md` | 新建 |
| `M04_code_generation.md` | 引用 NODE_MAP |
| `DATA_FLOW.md` | action 命名统一 |
| `PLAN.md` §8 | 勾选 + 链接本文 |
