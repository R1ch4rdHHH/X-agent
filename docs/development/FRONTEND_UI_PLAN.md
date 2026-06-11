# 前端页面规划（D4+）

> **交互与布局验收 SSOT**：见同目录 [`FRONTEND_INTERACTION_REQUIREMENTS.md`](./FRONTEND_INTERACTION_REQUIREMENTS.md)（实验隔离、状态机、多轮搜索图表、Review/总结、LLM、执行区居中）。

> 目标：三大能力——**运行新策略/实验**、**查看历史实验**、**查看 LLM 思考过程**。  
> 现状：最小 SPA 单页向导（`src/xagent/web/static/`），缺实验库与 LLM 审计视图。  
> 本文档为 **UI/IA 规划**，实现前需补齐部分后端 API 与 `llm_traces` 落盘。

---

## 1. 信息架构（IA）

```text
X-Agent Web
├── 全局壳层（Layout）
│   ├── 顶栏：Logo · 项目选择器 · 工作流状态 · 设置
│   ├── **实验进展条（全局，三页均可见）** ← 工作流 / 预算 / 活跃实验
│   └── 主导航（3 项）
│
├── [1] 工作区 Workspace    ← **仅**创建新实验（会话隔离）✅
├── [2] 实验库 History      ← 进行中 / 已完成 + 详情 ✅
└── [3] 思考链 Reasoning    ← LLM 思考过程
```

| 导航 | 用户目标 | 主要后端模块 |
|------|----------|--------------|
| **实验台** | 建项目、跑基线、发搜索指令、手动触发一轮/多轮实验 | M1, M2, M6, M7, M11 |
| **实验库** | 按项目浏览实验、对比指标、看 DSL/日志/产物 | M10, M8 artifacts, M9 |
| **思考链** | 按时间线看各阶段 LLM 输入输出与推理依据 | M1c, M2, M3, M5a, M5b, M6c（需 **trace 落盘**） |

**项目上下文**：三页共享「当前项目 `project_id`」，顶栏下拉切换；无项目时实验台引导创建，另两页显示空状态 + 跳转实验台。

### 1.1 实验进展（横切能力，三页必显）

用户需随时看到「跑到哪了、还剩多少、有没有在训」——不单列第四导航，而作为**壳层固定区块** + 实验台顶部强化。

| 维度 | 展示内容 | 数据来源 |
|------|----------|----------|
| **工作流阶段** | 步骤条：初始化 → 任务定义 → 基线 → 搜索 → … | M11 `workflow_state.json` |
| **搜索预算** | `budget_used / budget_total` 进度条 | M6a `rebuild_m6a_state` |
| **实验统计** | queued / running / succeeded / failed 计数芯片 | M10 Parquet |
| **基线进度** | manifest 每条 baseline 是否 succeeded | M2 manifest + M10 |
| **当前最优** | `best_primary_score` + experiment_id | M10 |
| **最近动态** | 最近 8 条实验状态（进行中高亮） | M10 |

**API**：`GET /api/projects/{id}/progress` ✅（MVP 已实现）  
**刷新**：默认每 3s 轮询（`active > 0` 或用户勾选「自动刷新」）；手动刷新按钮。

三页中的位置：

- **实验台**：完整进展卡片（流水线 + 预算 + 基线 + 最近实验）— 当前 SPA 已落地  
- **实验库**：列表顶栏摘要芯片（总数 / 进行中 / 最优分）+ 与列表联动高亮 running 行  
- **思考链**：时间线顶部显示「当前阶段 + 最近一条 M6 directive_id」（P1 与 trace 对齐）

---

## 2. 路由与页面结构

| 路由 | 页面 | 说明 |
|------|------|------|
| `/` | 重定向 → `/run` | |
| `/run` | 实验台 | 向导 + 运行控制 |
| `/history` | 实验库 | 列表 + 详情抽屉/子路由 |
| `/history/:eid` | 实验详情（可选深链） | 分享单实验 URL |
| `/reasoning` | 思考链 | 时间线 + 模块筛选 |
| `/reasoning/:trace_id` | 单条 trace 详情（可选） | |

实现期可继续 **多页 HTML** 或升级为 **Vite + Vue/React**；路由用 History API 或轻量 hash。

---

## 3. 功能一：实验台（Run）

### 3.1 页面分区

```text
┌─────────────────────────────────────────────────────────┐
│ 项目: [proj_xxx ▼]  状态: SEARCHING  [刷新]              │
├─────────────────────────────────────────────────────────┤
│ A. 数据与任务定义（折叠卡片，已完成可收起）              │
│    · 本地上传 | 服务器路径（已有）                       │
│    · Task Spec 预览/编辑 · [生成 Spec] [保存]            │
├─────────────────────────────────────────────────────────┤
│ B. 策略与搜索控制                                        │
│    · Manifest 摘要（M2：基线列表、nn_input_schema）      │
│    · [推进工作流] [跑基线] [运行 N 轮内层搜索]           │
│    · 高级：budget 剩余、use_mock / 真实 M8 开关（配置）  │
├─────────────────────────────────────────────────────────┤
│ C. 单次实验（可选「手动实验」）                          │
│    · 来源：当前 SearchDirective 预览（只读）             │
│    · 或：选择已有 DSL / 上传 dsl.yaml                    │
│    · Runner: NN | ML · [编译] [入队并执行]               │
├─────────────────────────────────────────────────────────┤
│ D. 实验进展（与全局壳层同源，实验台为完整版）            │
│    · 工作流步骤条 · 预算条 · 状态芯片 · 基线清单       │
│    · 进行中/最近实验时间线 · 自动刷新 3s               │
│ E. 本轮快捷结果（可合并进 D，链到实验库详情）           │
└─────────────────────────────────────────────────────────┘
```

### 3.2 关键交互

| 操作 | API（已有 / 待建） |
|------|-------------------|
| 创建项目 | `POST /api/projects`, `POST /api/projects/from-path` ✅ |
| 生成/保存 Spec | `finalize-spec`, `GET/PUT task_spec` ✅ |
| 推进工作流 | `POST .../advance` ✅ |
| 内层搜索一轮 | `POST .../run-search` ✅ |
| 任务质疑 | `POST .../challenge`, `POST .../ack-review` ✅ |
| 获取 Manifest | `GET .../manifest` ⬜ |
| 获取当前 Directive | `GET .../directives/latest` ⬜ |
| 手动 enqueue+run | `POST .../experiments/run` ⬜ |
| 工作流状态 | `GET .../state` ✅ |
| **实验进展聚合** | `GET .../progress` ✅ |

### 3.3 状态与禁用逻辑

- 无 `project_id`：仅 A 区可用。  
- 无 `task_spec`：B/C 禁用，提示先完成 A。  
- `workflow_state` 非 `SEARCHING/OPTIMIZING`：内层搜索按钮提示先 advance。  
- 运行中：按钮 loading，轮询 `GET .../experiments?status=running`。

---

## 4. 功能二：实验库（History）

### 4.1 列表页

顶栏**进展摘要**（来自 `/progress`）：`进行中 2 · 成功 12 · 最优 0.82 · 预算 8/50`

```text
┌─────────────────────────────────────────────────────────┐
│ 筛选: 状态▾ Runner▾ 时间▾  排序: 时间↓ / score↓  [刷新]  │
├─────────────────────────────────────────────────────────┤
│ □ | 实验ID | Runner | 状态 | primary_score | 指令# | 时间 │
│ □ | exp_…  | nn     | ok   | 0.82          | 24    | …    │
│ □ | exp_…  | ml     | fail | —             | —     | …    │
├─────────────────────────────────────────────────────────┤
│ 对比选中（2–4 条）: [对比指标] [对比 DSL diff]           │
└─────────────────────────────────────────────────────────┘
```

### 4.2 详情面板（右侧抽屉或 `/history/:eid`）

| Tab | 内容 | 数据来源 |
|-----|------|----------|
| **概览** | status, metrics, primary_score, 耗时, GPU | M10 + `metrics.json` |
| **架构** | `dsl_yaml` 高亮 YAML；跳转思考链 M3 trace | M10 |
| **训练** | `logs.txt` 尾部；`eval/cost` 曲线（有则） | artifacts |
| **产物** | `model_bundle/` 文件列表；下载 requirements | artifacts / M9 |
| **上下文** | directive_id, params_json, code_bundle 路径 | M10 |

### 4.3 API（待建为主）

| API | 说明 |
|-----|------|
| `GET /api/projects` | 项目列表（名称、创建时间、状态）⬜ |
| `GET /api/projects/{id}/experiments` | 分页、筛选、排序 ✅ 需扩展 query |
| `GET /api/projects/{id}/experiments/{eid}` | 详情 ✅ |
| `GET /api/projects/{id}/experiments/{eid}/artifacts` | 产物树 ⬜ |
| `GET /api/projects/{id}/experiments/{eid}/logs` | 日志流/尾部 ⬜ |

查询参数建议：`?status=succeeded&runner_type=nn&sort=-primary_score&limit=50&offset=0`。

---

## 5. 功能三：思考链（Reasoning）

### 5.1 现状与缺口

**已有、可部分展示（无完整 prompt）：**

| 来源 | 路径/字段 | 模块 |
|------|-----------|------|
| SearchDirective | `rationale`, `mutation_focus`（需持久化 directive） | M6 |
| Insight 文本 | `insights.parquet` | M5a |
| Task 质疑 | `reports/task_challenge_*.json` | M5b |
| Spec 推理依据 | `nn_input_schema.input_dim_rationale` | M2 |
| 实验 params | `params_json` | M10 |

**缺失（规划必须补）：**

- 统一 **`llm_traces`** 表/文件：每次 `chat_completion` 记录 module、messages、response、latency、token、关联 `project_id` / `experiment_id` / `directive_id`。

建议路径：

```text
data_lake/projects/{id}/llm_traces/
  partition_date=YYYY-MM-DD/traces.parquet
```

或追加 `events.parquet`（INTERFACE §6 已预留）。

### 5.2 页面布局

```text
┌─────────────────────────────────────────────────────────┐
│ 筛选: 模块▾ [M1c|M2|M3|M5a|M5b|M6c|全部]  时间▾  [刷新] │
├──────────────┬──────────────────────────────────────────┤
│ 时间线列表    │ 详情                                      │
│ · 10:01 M6c  │ Module: M6c — 语义建议                    │
│ · 10:00 M3   │ [System] …                               │
│ · 09:58 M2   │ [User]   snapshot + insights…            │
│ · 09:55 M1c  │ [Assistant] raw / parsed JSON              │
│              │ 关联: directive_id=24 → 实验 exp_…       │
└──────────────┴──────────────────────────────────────────┘
```

### 5.3 展示规范

- **消息气泡**：system / user / assistant 分色；JSON 响应提供「格式化 / 原始」切换。  
- **结构化解析**：M6c → SemanticAdvice；M3 → DSL 列表；M5b → challenges。  
- **关联跳转**：trace 行点击 → 实验库对应实验；directive → 实验台 B 区预览。  
- **敏感信息**：API Key 永不展示；prompt 中路径可脱敏配置。

### 5.4 API

| API | 说明 |
|-----|------|
| `GET /api/projects/{id}/llm-traces` | 分页列表，filter by module ⬜ |
| `GET /api/projects/{id}/llm-traces/{trace_id}` | 单条完整 messages ⬜ |
| `GET /api/projects/{id}/directives` | 历史 SearchDirective ⬜ |
| `GET /api/projects/{id}/insights` | M5a 洞察 + 可选相似度 ⬜ |

**后端改造点**：`llm_client.chat_completion` 内 hook 写 trace；各模块传入 `module="m6c"` 等 label。

---

## 6. 全局壳层与 UX 约定

### 6.1 顶栏

- **项目选择器**：最近 10 个项目 + 搜索；无则「+ 新建」跳转实验台。  
- **工作流徽章**：`task_define | baselining | searching | task_review | …` 颜色编码。  
- **运行指示**：队列中/运行中实验数（轮询 M10）。

### 6.2 设计 tokens

**配色以 [`FRONTEND_NEXT_PHASE.md`](./FRONTEND_NEXT_PHASE.md) §3 为准**：弃用米色浅底，默认 `theme-dark`（Agent IDE 风），可选冷灰 `theme-light`。

扩展语义色：

- 状态色：queued / running / succeeded / failed_oom / failed_error  
- 模块色：M1 蓝、M2 紫、M3 绿、M5 橙、M6 红（思考链时间线左侧色条）

### 6.3 实时性

| 场景 | 策略 |
|------|------|
| 实验运行中 | 每 3s 轮询 experiments 列表 |
| 工作流推进 | 单次 POST + 刷新 state |
| 思考链 | 静态为主；新 trace 写入后 WebSocket 可选（P2） |

---

## 7. 与现有最小 SPA 的迁移

| 现有 | 迁移到 |
|------|--------|
| 上传 + Spec | 实验台 A 区 |
| 工作流/搜索按钮 | 实验台 B 区 |
| 实验表 | 实验库列表（增强筛选） |
| 质疑面板 | 实验台 B 区 + 思考链 M5b 条目 |

建议目录：

```text
src/xagent/web/static/
  index.html          → 壳层 + 导航 outlet
  pages/
    run.html | run.js
    history.html | history.js
    reasoning.html | reasoning.js
  shared/
    api.js layout.js state.js
  styles/
    base.css components.css
```

或单页应用内 `#/run` `#/history` `#/reasoning` 由 `app.js` 路由切换（改动更小）。

---

## 8. 实施分期

### P0（可演示三栏）

1. 壳层 + 三路由 + 项目选择器  
2. **实验台**：迁移现有向导 + B 区控制  
3. **实验库**：列表 + 详情抽屉（metrics、dsl、logs 只读）  
4. **思考链**：只读聚合 **已有** 产物（directive 文件、insights、challenge reports、manifest rationale）— 无完整 prompt  

### P1（完整思考链）

1. `llm_traces` 落盘 + `llm_client` hook  
2. 思考链 API + 时间线 UI（完整 messages）  
3. 实验库分页/筛选/对比  
4. 持久化 `search_directives/` 历史

### P2（体验增强）

1. WebSocket 实验/工作流推送  
2. DSL diff、metrics 小图  
3. M1a 对话嵌入实验台 A 区  
4. 多项目仪表盘

---

## 9. 验收标准（DoD）

| 能力 | 验收 |
|------|------|
| **运行新实验** | 从实验台完成：建项目 → Spec → 至少 1 次真实或 mock 实验出现在 M10；状态从 queued→succeeded/failed 可见 |
| **查看以往实验** | 实验库可按项目列出全部分区实验；详情可看 metrics、DSL、日志尾部 |
| **实验进展** | 进展 API 返回工作流/预算/基线/最近实验；UI 步骤条与 running 状态可见且自动刷新 |
| **LLM 思考** | P0：能看到 rationale、insights、challenge、input_dim_rationale；P1：任意 M6c/M3 调用可点开完整 prompt/response |

---

## 10. 相关文档

- [PHASES_AND_GROUPS.md](PHASES_AND_GROUPS.md) — D4 原范围  
- [INTERFACE_CONTRACTS.md](../INTERFACE_CONTRACTS.md) — API 扩展基线  
- [DATA_FLOW.md](../DATA_FLOW.md) — 产物路径  
- [M10_metadata_lake.md](../modules/M10_metadata_lake.md) — 实验 Parquet

---

*版本：v0.1 | 与当前 MVP 后端对齐，LLM trace 为 P1 硬依赖*
