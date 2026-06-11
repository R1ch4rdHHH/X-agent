# 模型搜索 Agent Loop 方案（NADER / AutoResearch 对齐）

> **状态**：架构修正提案（SSOT）  
> **目标**：将 X-Agent 内层搜索从「单次 `run-search` 流水线」升级为 **Proposer → Modifier → Reflector → Proposer** 闭环，实现可解释、可复现的自迭代模型搜索。  
> **关联**：`docs/ARCHITECTURE.md`、`docs/DATA_FLOW.md`、`docs/modules/M06_search_controller.md`、`docs/modules/M05_reflection.md`

---

## 1. 理论来源与统一叙事

| 系统 | 核心叙事 | 闭环 |
|------|----------|------|
| **AutoResearch** | 假设 → 实验 → 从结果学习 → 下一假设 | 研究循环 |
| **NADER** | 多智能体：Reader（可选）+ **Proposer → Modifier** + 训练 + **Reflector** | 图 DSL + 经验 VDB 回流 Proposer/Modifier |
| **X-Agent（本方案）** | 业务 Task Spec 约束下的 **内层 Agent Loop** + M11 外层任务环 | YAML DSL + M10 实验湖 + Insight 回流 |

**原则**：X-Agent **不复制** NADER 的论文 Reader 与 Slurm 批训练形态，但 **复用同一闭环语义**；差异由 M1/M2/M11 承担（任务定义、manifest 基线、工作流）。

---

## 2. 四角色定义（X-Agent 映射）

```mermaid
flowchart LR
  subgraph Loop["内层 Agent Loop（每搜索轮）"]
    P[Proposer\n下一步优化方向]
    M[Modifier\n落地为可训练架构]
    E[Executor\nM7→M8 训练]
    R[Reflector\n提炼经验]
    P --> M --> E --> R --> P
  end

  M10[(M10 实验湖)]
  INS[(insights.parquet\n+ FAISS)]
  E --> M10
  R --> INS
  INS --> P
  M10 --> P
```

| 角色 | 职责（理论） | X-Agent 模块 | 输入 | 输出 |
|------|--------------|--------------|------|------|
| **Proposer** | 读历史实验 + 反思，提出**下一步优化方向**（搜什么、从谁变异、探索/利用） | **M6**（主）+ M6b BO | `experiments` 快照、`insights`、预算 | `SearchDirective` + `ProposalBrief` |
| **Modifier** | 把方向变为**可执行结构**（图/YAML），校验合法 | **M3** + **M4** | `SearchDirective`、父实验 DSL、`insights` | `ArchitectureDSL[]`、`code_bundle/` |
| **Executor** | 训练、打分、落盘 | **M7** + **M8** + **M10** | bundle、task_spec | `experiment_id`、metrics |
| **Reflector** | 从本轮/近期成败提炼**可检索经验** | **M5a**（主）+ 规则摘要 | 本轮 `experiment_ids`、日志、指标 | `insights.parquet` 行 + 可选 `round_summary` |
| **Reader**（P2） | 外部知识（论文、最佳实践） | 未实现 | — | `external_hints` |

**与现状差异（需修正）**：

| 问题 | 现状 | 修正后 |
|------|------|--------|
| Reflector → Proposer | M6 读 FAISS，但 M5a 未自动写 insights | 每轮/每 N 实验强制 `reflect` |
| Reflector → Modifier | M3 prompt 无 insights | Modifier 阶段注入 top-k insights |
| 「一轮」语义 | 仅 `run-search` 一次 API | `SearchRound` 实体：proposal → modify → train → reflect |
| 自迭代 | 靠用户多次点按钮 | `AgentLoopRunner` 可单轮/多轮/直到预算 |

---

## 3. 模型搜索迭代方案（Search Round）

### 3.1 一轮的定义

**一轮（Search Round）** = 一次完整的 Agent Loop，产生：

- `round_id`（单调递增）
- `directive_id`（= 原 `SearchDirective.directive_id`）
- `experiment_ids[]`（本轮训练的所有实验）
- `proposal_brief`（给人读的一句话方向）
- `reflection_ids[]`（本轮写入的 insight_id）

与前端「多轮搜索」对齐：每成功执行 `POST .../agent-loop/step`（或增强后的 `run-search`）记为一轮。

### 3.2 单轮状态机

```mermaid
stateDiagram-v2
  [*] --> propose: round_start
  propose --> modify: directive_ok
  modify --> execute: dsl_compiled
  execute --> wait_train: enqueued
  wait_train --> reflect: all_terminal
  reflect --> [*]: insights_written
  propose --> failed: budget_exhausted
  failed --> [*]
```

| 状态 | 负责 | 持久化 |
|------|------|--------|
| `propose` | M6 + InsightStore 检索 | `rounds/{id}/proposal.json` |
| `modify` | M3、M4 | `rounds/{id}/architectures.yaml` |
| `execute` | M7、M8 | M10 行 + artifacts |
| `reflect` | M5a | insights.parquet + `rounds/{id}/reflection.json` |

### 3.3 多轮自迭代（外层 of 内层）

在 **同一 Task Spec** 下，重复 Search Round 直到：

1. `budget_used >= budget_total`
2. 连续 `stagnation_rounds` 无 primary_score 改进（M6a）
3. M11 切入 `task_review`（M5b 外层环）
4. 用户 `pause` / `stop`

```mermaid
flowchart TB
  START[进入 searching/optimizing] --> LOOP{预算且未停滞?}
  LOOP -->|yes| ROUND[AgentLoopRunner.run_one_round]
  ROUND --> LOOP
  LOOP -->|no| OUTER[M5b 或 final_eval]
```

**与 M11 关系**：M11 仍管「阶段」（基线 / 搜索 / 审查 / 完成）；**Agent Loop 只在 searching/optimizing 内运行**。

---

## 4. Agent Loop 运行时设计

### 4.1 新组件：`AgentLoopRunner`

建议路径：`src/xagent/m6_loop/agent_loop.py`

```python
# 概念接口（实现期写入 INTERFACE_CONTRACTS.md）
def run_one_round(
    project_id: str,
    *,
    wait_for_training: bool = True,
    llm_fn=...,
) -> SearchRoundResult: ...

def run_until_budget(
    project_id: str,
    *,
    max_rounds: int | None = None,
    wait_for_training: bool = True,
) -> list[SearchRoundResult]: ...
```

**`run_one_round` 步骤**（严格顺序）：

1. **`reflect_pre`**（可选）：若距上次反思已满 N 个**新终态**实验 → `generate_modeling_insights`
2. **`propose`**：`get_next_directive()` → 写 `ProposalBrief`（从 directive.rationale + semantic 提炼）
3. **`modify`**：`generate_architectures(directive, insights=...)` → `compile_and_validate` 每个 DSL
4. **`execute`**：对每个架构 `enqueue_and_run` / mock → 收集 `experiment_ids`
5. **`wait_train`**（若 `wait_for_training`）：轮询 M10 直至本轮 id 全部 terminal
6. **`reflect_post`**：对本轮实验调用 `reflect_on_round()` → 写 insights + FAISS rebuild
7. **返回** `SearchRoundResult`

### 4.2 Proposer 增强（M6）

在现有三通道仲裁之上，**强制**：

```text
LLM 输入 = M6a snapshot + top_k insights (FAISS) + 上一轮 round_summary
LLM 输出 = SemanticAdvice + proposal_brief（一句话方向）
```

新增字段（可写入 `SearchDirective` 或旁路 JSON）：

- `proposal_brief: str` — UI 时间轴展示
- `parent_experiment_id: str | null`
- `exploration_exploitation: float`

**MOG 等价物**：不引入 NADER 的 BlockGraphManagement 全量移植；用 M10 `experiments.parquet` + `rounds.jsonl` 记录父子关系（`parent_experiment_id`、`round_id`）。

### 4.3 Modifier 增强（M3）

`generate_architectures` 的 prompt **必须**包含：

- `SearchDirective`（已有）
- `retrieved_insights: list[{text, score}]`（新增）
- `last_round_summary`（新增，来自上一轮 reflect）

与 M4 边界不变：Modifier **不**生成 Python，只产出/变异 DSL。

### 4.4 Reflector 增强（M5a）

新增：

```python
def reflect_on_round(project_id: str, round_id: int, experiment_ids: list[str]) -> list[str]:
    """对比本轮实验 + 父实验 + 近期失败模式，写 1~3 条 insight。"""
```

触发策略（`config.yaml`）：

```yaml
search:
  insight_every_n_experiments: 5   # 全局兜底
  reflect_after_each_round: true   # 每轮必反思（推荐 true）
  reflect_on_failure: true         # 本轮全失败时额外写 failure_pattern
```

**回流**：

- Proposer：`InsightStore.search_similar_insights(snapshot_embedding)`
- Modifier：同项目 `get_insights(top_k=5)` 或 round 内全量

### 4.5 Reader（P2，可选）

| 阶段 | 内容 |
|------|------|
| P0 | 无 Reader；灵感仅来自实验与 Task Spec |
| P2 | `external_hints.json`：人工/离线导入；Proposer prompt 可选引用 |
| P3 | 类似 NADER 论文流水线，输出写入 InsightStore `source=reader` |

---

## 5. API 与工作流修正

### 5.1 API（建议）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/projects/{id}/agent-loop/step` | 跑 **一轮** Agent Loop（替代语义增强的 run-search） |
| POST | `/api/projects/{id}/agent-loop/run` | 跑至预算/停滞/上限轮数（后台任务 + pending_task） |
| GET | `/api/projects/{id}/agent-loop/rounds` | 列表：每轮 brief、experiment_ids、directive_id |
| GET | `/api/projects/{id}/agent-loop/rounds/{round_id}` | 单轮详情 |

**兼容**：`POST .../run-search` 内部改为调用 `AgentLoopRunner.run_one_round`，避免双实现。

### 5.2 M11 衔接

```text
BASELINING 完成 → （可选 TASK_REVIEW）
→ SEARCHING：
    while budget:
        AgentLoopRunner.run_one_round()
        if should_task_review(): → TASK_REVIEW
→ OPTIMIZING / FINAL_EVAL → COMPLETED
```

`advance` 在 searching 阶段可表示「若未自动跑 loop，则推进一步并触发一轮」（与 UI「推进一步」一致）。

---

## 6. 数据模型补充

### 6.1 `data_lake/projects/{id}/search_rounds.jsonl`

每行：

```json
{
  "round_id": 3,
  "directive_id": 12,
  "started_at": "2026-05-26T02:00:00Z",
  "finished_at": "2026-05-26T02:15:00Z",
  "proposal_brief": "在最佳 MLP 上增加 BN 并缩小学习率",
  "experiment_ids": ["eid_a", "eid_b"],
  "parent_experiment_id": "eid_parent",
  "insight_ids": ["ins_1", "ins_2"],
  "best_score_in_round": 0.82,
  "status": "succeeded"
}
```

### 6.2 M10 `experiments.parquet` 扩展列（P1）

| 列 | 说明 |
|----|------|
| `round_id` | 所属搜索轮 |
| `parent_experiment_id` | Proposer 选的父实验 |

### 6.3 前端

- 「搜索与图表」Tab：时间轴读 `search_rounds.jsonl`（可弃用纯 localStorage）
- 每轮展示 `proposal_brief` + Reflector 摘要（最新 insight 一条）

---

## 7. 与 NADER / AutoResearch 对照（修正后）

| 环节 | NADER | AutoResearch | X-Agent（本方案） |
|------|-------|--------------|-------------------|
| 假设/方向 | Proposer + MOG + inspiration | 自然语言假设 | **M6 Proposer** + insights + BO |
| 实现 | Modifier 改 block 图 | 代码/实验脚本 | **M3+M4** YAML→bundle |
| 验证 | Slurm 训练 | 实验执行 | **M7+M8** |
| 学习 | Reflector → VDB | 论文式讨论/笔记 | **M5a** → InsightStore |
| 闭环 | 下轮 Proposer 检索 experience | 下一轮假设 | **下轮 propose 强制读 insights** |
| 任务边界 | 数据集固定 | 研究问题 | **M1 Task Spec + M5b 外层** |

---

## 8. 实施分期

| 阶段 | 交付 | 验收 |
|------|------|------|
| **P0** | `AgentLoopRunner.run_one_round`；`run-search` 委托；`reflect_after_each_round`；M3 注入 insights | 连续 3 轮 run-search 后 insights.parquet 非空，且第 3 轮 directive 的 LLM 输入含 insights |
| **P1** | `search_rounds.jsonl`；API `GET rounds`；M10 写 `round_id`；前端时间轴接后端 | 详情页轮次与后端一致 |
| **P2** | `agent-loop/run` 后台多轮；停滞→M5b；`proposal_brief` UI | 单按钮「自动搜索至预算」 |
| **P3** | Reader 可选；MOG 可视化（实验父子图） | 与 NADER 论文图对照 demo |

---

## 9. ADR 草案（待评审）

**ADR-013：内层搜索采用 Proposer–Modifier–Reflector Agent Loop**

- **决策**：内层搜索的标准单元为 `SearchRound`，由 `AgentLoopRunner` 串联 M6→M3→M4→M7→M8→M5a，Reflector 产出必须回流 Proposer/Modifier。
- **拒绝**：仅 M6 读 insights 而 M5a 不自动执行；M3 与 M6 重复承担「提议」职责且无 round 边界。
- **后果**：`run-search` 语义变更为「一轮 loop」；需迁移前端轮次存储到 `search_rounds.jsonl`。

---

## 10. 修订记录

| 日期 | 说明 |
|------|------|
| 2026-05-26 | 初版：NADER/AutoResearch 对齐、四角色映射、SearchRound、AgentLoopRunner、API 与分期 |
