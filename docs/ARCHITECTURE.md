# 系统架构

## 1. 逻辑分层

```
┌─────────────────────────────────────────────────────────────┐
│  交互层                                                      │
│  Web UI · M1a 业务对话 · M1b 数据探针 · M1c 建模目标推理      │
└───────────────────────────────┬─────────────────────────────┘
                                │ Task Spec (YAML)
┌───────────────────────────────▼─────────────────────────────┐
│  智能体层                                                      │
│  M2 元分析 → M6 搜索控制 ⇄ M3 架构 → M4 代码                  │
│              ↕ M5a 建模反思    M5b 任务反思（外层）            │
└───────────────────────────────┬─────────────────────────────┘
                                │ Code Bundle · SearchDirective
┌───────────────────────────────▼─────────────────────────────┐
│  执行层                                                      │
│  M7 派发队列 → M8 训练沙箱 → M9 模型仓库/上线                  │
└───────────────────────────────┬─────────────────────────────┘
                                │ Experiment Artifact
┌───────────────────────────────▼─────────────────────────────┐
│  基础设施层                                                    │
│  M10 Parquet 元数据湖 · M11 工作流状态机 · M12 监控/安全       │
└─────────────────────────────────────────────────────────────┘
```

## 2. 双层循环

### 2.1 内层循环（建模搜索环）

**目标**：在当前 Task Spec 下搜索最优架构与超参。

```
M6 → M3 → M4 → M7 → M8 → M10
 ↑                    ↓
 └──── M5a ←──────────┘
```

| 阶段 | 模块 | 产出 |
|------|------|------|
| 决策 | M6a–d | `SearchDirective` |
| 设计 | M3 | `List[ArchitectureDSL]` |
| 编译 | M4 | `code_bundle/` |
| 执行 | M7→M8 | `ExperimentArtifact` |
| 记忆 | M10 | `experiments.parquet` 行 |
| 反思 | M5a | `insights.parquet`（每 5 实验） |

**终止内层轮次条件**（由 M6/M11 共同判断）：

- 达到 `budget_total` 实验次数
- 连续 N 轮无改进（配置项，默认与停滞检测联动）
- 工作流转入外层检查点

### 2.2 外层循环（任务验证环）

**目标**：审视任务定义是否偏离业务意图。

**触发检查点**：

1. 基线实验全部完成（`BASELINING` → `TASK_REVIEW`）
2. 内层性能停滞 ≥10 轮（M6a `performance_trend`）
3. 异常信号：失败率过高、代价函数异常、泄露列仍被使用
4. 用户手动触发

```
M5b → TaskChallengeReport
        ├─ auto_fixable=true  → M1c 修正 Task Spec → 重启内层
        └─ false              → 前端待用户确认
```

## 3. M6 搜索控制器内部结构

```
                    ┌─────────────┐
                    │   M6a 状态   │←── M10 实验重建
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
      ┌─────────┐    ┌─────────┐    ┌─────────┐
      │ M6b BO  │    │ M6c LLM │    │ 规则引擎 │
      │ Optuna  │    │ 语义建议 │    │ (M6d内) │
      └────┬────┘    └────┬────┘    └────┬────┘
           └───────────────┼───────────────┘
                           ▼
                    ┌─────────────┐
                    │ M6d 仲裁器   │
                    └──────┬──────┘
                           ▼
                  SearchDirective
```

**仲裁优先级（硬规则）**：

1. 失败率 > 阈值 → 采纳 M6c 失败恢复（减复杂度、换基线等）
2. 预算剩余 < 20% → 偏向 M6b 利用（top trial 邻域）
3. 否则按 M6c 的 `exploration_exploitation_ratio` 融合 M6b/M6c 建议

## 4. 内层 Agent Loop（Proposer → Modifier → Reflector）

内层搜索的标准闭环（对齐 NADER / AutoResearch 的「假设→实验→学习→下一假设」）：

```
Proposer (M6) → Modifier (M3+M4) → Executor (M7+M8) → Reflector (M5a) ─┐
     ↑___________________________________________________________________|
```

| 角色 | 模块 | 产出 |
|------|------|------|
| Proposer | M6（+ M6b BO） | `SearchDirective`、`proposal_brief` |
| Modifier | M3、M4 | `ArchitectureDSL[]`、`code_bundle/` |
| Executor | M7、M8、M10 | `experiment_id`、metrics、artifacts |
| Reflector | M5a | `insights.parquet`（FAISS 回流 Proposer/Modifier） |

**一轮搜索** = 上述四步各执行一次，记为 `SearchRound`；由 `AgentLoopRunner` 编排（见 [`AGENT_SEARCH_LOOP.md`](AGENT_SEARCH_LOOP.md)）。

外层环（M5b、M11）不变：审查 Task Spec、基线、终评等与 Agent Loop 正交。

## 5. 与 NADER / AutoResearch 的对照

| 概念 | NADER / AutoResearch | X-Agent |
|------|----------------------|---------|
| 架构表示 | Graph | `ArchitectureDSL` YAML |
| 变异 | 图操作 / 假设 | LLM 语义变异（M3，Modifier） |
| 实验循环 | Proposer→Modifier→训练→Reflector→Proposer | **Agent Loop**（同上） |
| 经验回流 | Chroma VDB → Proposer/Modifier | InsightStore FAISS → M6 + M3 |
| 代码生成 | 模板/编译 | M4 Jinja2 + 拓扑排序 forward |
| 任务定义 | 常由人设定 | M1 从业务语言推导 metric |

## 6. 部署拓扑（单机）

```
┌──────────────────────────────────────────┐
│  Host (1× GPU)                            │
│  ┌────────────┐  ┌─────────────────────┐ │
│  │ FastAPI    │  │ M11 Workflow Loop    │ │
│  │ + Static   │  │ M7 Task Runner       │ │
│  │   Web UI   │  │ M12 Metrics :9090    │ │
│  └────────────┘  └──────────┬──────────┘ │
│                             │ 串行       │
│                    ┌────────▼────────┐   │
│                    │ M8 Conda/Docker │   │
│                    │  (GPU 独占)      │   │
│                    └─────────────────┘   │
│  ./data_lake/  ./model_registry/         │
└──────────────────────────────────────────┘
```

**队列策略**：单消费者；`nvidia-smi` 查询 GPU 利用率 < 阈值则 dequeue；失败重试提升 `priority`。

## 7. 模块矩阵

| 模块 | 层 | 同步/异步 | 持久化 | LLM |
|------|-----|-----------|--------|-----|
| M1a | 交互 | 同步 API | 对话 JSON | ✅ |
| M1b | 交互 | 同步 | 探针 JSON | ❌ |
| M1c | 交互 | 同步 | task_spec.yaml | ✅ |
| M2 | 智能体 | 同步 | manifest yaml | ✅ |
| M3 | 智能体 | 同步 | dsl yaml | ✅ |
| M4 | 智能体 | 同步 | code bundle | ❌ |
| M5a | 智能体 | 批/触发 | insights.parquet | ✅ |
| M5b | 智能体 | 触发 | challenge json | ✅ |
| M6 | 智能体 | 同步 | optuna + M10 | 部分 |
| M7 | 执行 | 常驻异步 | 队列状态 | ❌ |
| M8 | 执行 | 子进程 | artifacts | ❌ |
| M9 | 执行 | 按需 | registry 文件 | ❌ |
| M10 | 基础 | 同步 IO | parquet | ❌ |
| M11 | 基础 | 轮询 | project state | ❌ |
| M12 | 横切 | 常驻 | logs/metrics | ❌ |

## 8. 代码组织（实现阶段约定）

```
src/
  shared/
    types.py          # SearchDirective, ArchitectureDSL, ...
    dsl_models.py     # Pydantic DSL
    stores/           # ExperimentStore, InsightStore
  m1_task/
  m2_meta/
  ...
  web/
    api/              # FastAPI routes
    static/           # SPA
```

各模块**仅通过** `docs/INTERFACE_CONTRACTS.md` 中函数签名及共享类型交互，禁止跨模块直接读对方内部文件（M10 store API 除外）。
