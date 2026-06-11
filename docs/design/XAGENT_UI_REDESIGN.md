# X-Agent 前端重设计规划（SwanLab 参考版）

> **版本**：2026-05-27  
> **范围**：`X-agent/src/xagent/web/` 单页应用（Hash SPA + FastAPI 静态托管）  
> **关联文档**：[`FRONTEND_UI_PLAN.md`](../development/FRONTEND_UI_PLAN.md)、[`FRONTEND_INTERACTION_REQUIREMENTS.md`](../development/FRONTEND_INTERACTION_REQUIREMENTS.md)、[`INTERFACE_CONTRACTS.md`](../INTERFACE_CONTRACTS.md)  
> **状态**：**P0–P2 已落地**（Vanilla + CDN 组件，2026-05-27）；未做 Vite+Vue 全量迁移（规划为可选后续）。

---

## 0. 执行摘要

当前 X-Agent Web 已具备「创建工作区 → 实验库列表 → 单会话多 Tab 控制台」的完整闭环，但**信息密度与交互层次**仍接近内部工具：8 个详情 Tab 挤在单卡片、1500+ 行 `history.js`、轮询代替实时通道、图表与表格能力弱于 SwanLab 类实验平台。本规划在**保留现有 FastAPI 契约**前提下，借鉴 SwanLab 的**实验侧栏 + 表格/图表双视图 + 多实验对比 + 环境/日志分区**，重构为面向 AutoML/因果 Agent 的「Run 中心」产品壳，并分三阶段交付。

---

## 1. 现状审计（Current UI Audit）

### 1.1 技术栈与文件地图

| 层级 | 路径 | 职责 |
|------|------|------|
| 入口 | `static/index.html` | 单 HTML：侧栏 3 项 + 工作区页 + 实验库列表/详情（~440 行 DOM） |
| 样式 | `static/styles.css` + `styles/tokens.css` | Design tokens（亮/暗）、~1800 行组件样式 |
| 路由 | `static/js/router.js` | Hash：`#/workspace`、`#/history/{id}?tab=`、`#/reasoning/{id}`（后者重定向） |
| 工作区 | `static/js/workspace.js` | 创建会话、意图分析、Task Spec 生成 |
| 实验库 | `static/js/history.js` | **~1534 行**：列表、详情、8 Tab、轮询、Review、图表 |
| 图表 | `static/js/charts.js` | 自绘 SVG 折线/柱状（无 ECharts） |
| 任务 FSM | `run_controller.js`、`task_state.js` | 按钮防抖、后台 job 轮询 |
| 后端 | `web/app.py` | FastAPI + `StaticFiles`；40+ REST 端点 |

### 1.2 信息架构（现状）

```text
侧栏
├── 工作区 (#/workspace)     — 仅「创建新实验」长表单
├── 实验库 (#/history)       — 列表 + 详情（同页切换 hidden）
└── 思考链 (data-route)    — 实为跳转 history 的 llm Tab，无独立页

实验库详情 (#/history/{session_id}?tab=)
├── 顶栏：run-command-bar（阶段徽章 + 预算条 + 停止/训练代码）
├── workflow-pipeline + 8× detail-tab-btn
└── Tab 面板：console | training-code | search | review | summary | llm | manifest | config
```

### 1.3 关键痛点（附文件定位）

| # | 痛点 | 证据 | 用户影响 |
|---|------|------|----------|
| P1 | **详情页认知过载** | `index.html` L214–223：8 个 Tab 同处 `detail-header-card`；Review 操作在 console 与 review Tab **重复**（L265–272 vs L367–374） | 找不到「现在该做什么」；主操作淹没 |
| P2 | **「思考链」导航名不副实** | `main.js` L32–36：无 `#page-reasoning`，仅 `Router.goSession(id, "llm")` | 用户以为独立产品模块，实为子 Tab |
| P3 | **God Module** | `history.js` 单文件承担列表/详情/轮询/图表/Review/导出 | 难维护、易回归；无法按路由懒加载 |
| P4 | **轮询成本高** | `history.js` L535 `setInterval(poll, 1500)` 训练日志；L1077 详情 3s 全量 `loadDetail` | 多 Tab 打开时重复请求；无增量 WS |
| P5 | **图表能力弱** | `charts.js` 仅单序列折线 + 状态柱；无多 Run 对比、缩放、图例 | 无法对标 SwanLab「多实验同图」 |
| P6 | **实验列表非表格化** | `hist-session-list` 为 `<ul>` 卡片列表（`history.js` renderList） | 难排序/筛选/批量对比 |
| P7 | **代码与 Spec 只读 `<pre>`** | `index.html` L305–311、L419 | 无高亮、折叠、diff；审代码体验差 |
| P8 | **宽屏空白** | `content-center` + 单栏卡片（`FRONTEND_INTERACTION_REQUIREMENTS.md` §2 已记录） | 27" 显示器右侧大面积浪费 |
| P9 | **无全局会话切换器** | 侧栏无「最近实验」；换项目需回列表 | 多任务并行效率低 |
| P10 | **缺失产品模块入口** | Model Zoo、Settings、Dashboard 未在 UI 暴露（后端/规划有 `MODEL_ZOO_PLAN.md`） | 能力藏在 API/文档 |
| P11 | **图标与视觉层级** | 侧栏 `nav-icon` 为 Unicode（`+` `▣` `↺`）；`brand-icon` 为 `◇` | 观感偏原型/demo |
| P12 | **状态反馈分散** | Toast（`toast.js`）+ 行内 `status-line` + banner；错误无统一 Empty/Error 组件 | 失败时不知重试入口 |
| P13 | **Hash 路由局限** | `router.js` 无 `history` API 模式 | 企业内部分享、SEO 次要但深链 tab 易丢 |
| P14 | **生成式范式误导** | `index.html` L110 `generative` 带 title 未实现，仍可点选 | 创建后失败路径长 |

### 1.4 已有优点（应保留）

- **会话隔离**模型清晰：`proj_*` = `session_id` = `project_id`（`workspace.js` → `history` 深链）。
- **Design tokens** 已抽离（`tokens.css`），亮/暗主题切换（`theme.js`）。
- **执行区居中**意图正确（`.execution-panel`、`.content-center`）。
- **RunController** 对长任务有 FSM（`run_controller.js`），与后端 `ui_state` 对齐。
- **API 面较全**：progress、rounds、experiment-graph、review、training-code 等已就绪，缺的是**呈现层**而非后端从零建设。

---

## 2. SwanLab 参考研究

### 2.1 SwanLab 界面模式摘要（来源：官方文档与 Changelog）

| 模式 | 描述 | 文档依据 |
|------|------|----------|
| **项目 → 实验列表** | 集中式仪表板，侧边栏列出实验，可筛选/排序、拉宽侧栏 | [Changelog 2025.07](https://docs.swanlab.cn/en/guide_cloud/general/changelog.html) |
| **表格视图** | 列：`实验名 - 元信息 - 配置 - 指标`；全局排序/筛选/列显隐 | [查看实验结果](https://docs.swanlab.cn/guide_cloud/experiment_track/view-result.html) |
| **图表对比视图** | 多实验同一指标叠加曲线；悬停高亮对应曲线 | 同上 + GitHub README |
| **Logs / Environment** | 终端输出可搜可下；硬件/Git/依赖自动采集 | 同上 |
| **移动端** | 远程查看训练进度 | 同上 |
| **深色品牌** | Logo 支持 `prefers-color-scheme`；云版 UI 持续迭代（2025.12 新 UI） | self-hosted README |

### 2.2 借鉴 vs 差异（X-Agent 定位）

| SwanLab 能力 | 是否借鉴 | X-Agent 差异与适配 |
|--------------|----------|-------------------|
| 实验侧栏 + 筛选排序 | ✅ 借鉴 | 侧栏项是 **Agent Run（session）** 而非单次 `swanlab.log`；需显示 **workflow 阶段**、预算、活跃训练数 |
| 表格视图对比超参/指标 | ✅ 借鉴 | 列除 metric 外增加 **runner_type、directive_id、round_id、primary_score** |
| 多曲线对比图 | ✅ 借鉴 | 纵轴多为 **primary_score / business cost**；需支持 **按 round 分组**（MOG 谱系） |
| 环境/Git 页签 | ⚠️ 部分 | 已有 manifest/task_spec；可增加 **Environment** 折叠（conda、GPU 来自 `config` + 会话 meta） |
| 日志 Tab | ✅ 借鉴 | 区分 **训练子进程日志** vs **activity.log 工作流摘要**（现状已分，需 UI 统一为「Logs」子 Tab） |
| 在线协同/分享 | ⏸ P2 | 内网部署优先；分享链接可用只读 token API |
| 自定义 ECharts | ⚠️ P1 可选 | Agent 图表以 **搜索轮次、实验状态、得分趋势** 为主，非通用训练曲线库 |
| **Agent Loop 阶段** | ❌ SwanLab 无 | **StageTimeline**（propose→modify→execute→reflect）为 X-Agent 独有 |
| **Review / Task Spec 修订** | ❌ SwanLab 无 | **ChatReviewDrawer** + 质疑列表（M5b）为独有主路径 |
| **Model Zoo / 模板变异** | ❌ SwanLab 无 | 独立导航 **模型库**（见 `MODEL_ZOO_PLAN.md`） |

---

## 3. 目标信息架构（New IA）

### 3.1 应用壳层（App Shell）

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ [Logo X-Agent]  [Workspace ▼ 当前: proj_abc]     [⌘K] [主题] [设置]    │
├──────────┬──────────────────────────────────────────────────────────────┤
│ 主导航    │  二级上下文栏（面包屑 / Run 状态芯片 / 全局进度）              │
│          ├──────────────────────────────────────────────────────────────┤
│ Dashboard│  ┌─ 可选：实验 Run 侧栏（可折叠、可调宽）─┐  主内容区          │
│ Projects │  │ 筛选 · 排序 · 最近访问              │  （表格/图表/阶段） │
│ Runs ★   │  └────────────────────────────────────┘                      │
│ Model Zoo│                                                              │
│ Data     │                                                              │
│ Settings │                                                              │
└──────────┴──────────────────────────────────────────────────────────────┘
```

**导航映射（旧 → 新）**

| 新导航 | 旧实现 | 说明 |
|--------|--------|------|
| **Dashboard** | （无） | 全局：进行中 Run 数、失败告警、最近最优分 |
| **Projects / Workspaces** | `#/workspace` + 创建流 | 「新建」为主 CTA；列表并入 Projects |
| **Runs / Sessions** | `#/history` + 详情 | 核心工作台；SwanLab 式侧栏+主区 |
| **Model Zoo** | （无 UI） | 读 `registry` API（P1 后端补齐后） |
| **Data** | Workspace 数据源段 | `GET /api/datasources` 管理视图 |
| **Settings** | `config.yaml` 只读镜像 | LLM、conda、预算默认值 |

### 3.2 Run 详情页内 IA（单会话）

将现有 8 Tab **重组为 4 个主区 + 2 个抽屉**：

| 主区 | 包含原 Tab | 布局 |
|------|------------|------|
| **Overview** | console 上半（阶段条、预算、操作） | 顶：StageTimeline + 主 CTA；中：执行面板；底：KPI 芯片 |
| **Experiments** | console 表格 + search 图表/时间轴/MOG | 左：Run 列表（表格）；右：MetricChart + Round 筛选 |
| **Review** | review + 部分 challenge | 右侧 **ChatReviewDrawer**（可钉住）；质疑列表主栏 |
| **Artifacts** | training-code, manifest, config, summary | 子 Tab：Code \| Spec \| Bundle \| Export |
| **Logs**（提升为顶栏 Tab） | console 日志 + activity | 双通道：Training \| Workflow |
| **Traces**（原思考链/llm） | llm | 时间线；从侧栏独立入口进入 |

**移除重复**：Review 按钮只保留在 Review 区与 Overview 的「待审查」横幅。

### 3.3 API → 新界面映射表

| UI 表面 | HTTP API | 模块 |
|---------|----------|------|
| 创建 Run | `POST /api/sessions`, `from-datasource`, `from-path`, `from-database` | M1 |
| 意图 | `GET/PUT .../intent`, `POST .../intent/analyze`, `POST .../task-spec/generate` | M1 |
| Run 列表 | `GET /api/sessions` | web/sessions |
| Run 概览 | `GET /api/sessions/{id}`, `GET /api/projects/{id}/progress`, `GET .../state` | M11+M6 |
| 工作流推进 | `POST /api/projects/{id}/advance` | M11 |
| 搜索 | `POST .../run-search`, `.../agent-loop/run`, `GET .../jobs/{job_id}` | M6+M7 |
| 轮次 | `GET .../agent-loop/rounds`, `.../rounds/{round_id}` | M6 |
| 实验表 | `GET .../experiments`, `.../experiments/{eid}` | M10 |
| 图表/谱系 | `GET .../experiment-graph` | M6 MOG |
| 训练日志 | `GET .../runs/{run_id}/logs?offset=` | M8 |
| 训练代码 | `GET .../runs/{run_id}/training-code` | M4/M8 |
| Review | `GET .../challenge/latest`, `POST .../challenge`, `GET/POST .../review/*` | M5b |
| Spec/Manifest | `GET .../task_spec`, `manifest`, `directives/latest` | M1/M2/M6 |
| LLM 审计 | `GET /api/sessions/{id}/llm-traces` | shared |
| 取消 | `POST .../tasks/cancel`, `.../agent-loop/jobs/{id}/cancel` | web jobs |

---

## 4. 用户旅程与流程图

### 4.1 旅程总览

| 阶段 | 用户目标 | 成功标准 |
|------|----------|----------|
| Onboarding | 连接数据、理解隔离 | 创建首个 `proj_*`，看到意图摘要 |
| Session 配置 | 确认 Task Spec | `task_define` → 可进基线 |
| Search | 自动/手动多轮搜索 | 预算消耗可见、得分趋势上升 |
| Review | 响应 M5b 质疑、改 Spec | 草案应用后继续搜索 |
| Deploy | 导出 model_bundle | 终评完成、下载产物与 requirements |

### 4.2 流程图（Mermaid）

#### 4.2.1 新用户 Onboarding

```mermaid
flowchart TD
  A[打开 X-Agent] --> B{已有 Run?}
  B -->|否| C[Dashboard 空状态 CTA]
  C --> D[Projects: 新建 Run]
  D --> E[选择数据源/上传/路径]
  E --> F[填写业务意图]
  F --> G[POST 创建 + analyze intent]
  G --> H{意图确认}
  H -->|编辑| F
  H -->|确认| I[生成 Task Spec]
  I --> J[跳转 Runs 详情 Overview]
  J --> K[提示: 推进基线]
```

#### 4.2.2 启动搜索

```mermaid
flowchart TD
  A[Runs 详情 Overview] --> B{workflow_state}
  B -->|baselining| C[advance 或等待基线]
  C --> D[baselining 完成]
  B -->|searching| D
  D --> E{用户选择}
  E -->|单轮| F[POST run-search]
  E -->|多轮| G[POST agent-loop/run]
  F --> H[RunController polling]
  G --> H
  H --> I[Experiments 表 + 日志增量]
  I --> J{task_review?}
  J -->|是| K[Review 流程]
  J -->|否| L[继续搜索或 finish-search]
```

#### 4.2.3 搜索中 Round Review（M5b）

```mermaid
flowchart TD
  A[搜索进行中] --> B[后端 checkpoint: round_review]
  B --> C[Overview 横幅: 待审查]
  C --> D[打开 Review 区]
  D --> E[GET challenge/latest]
  E --> F[ChatReviewDrawer 对话]
  F --> G[POST review/chat]
  G --> H[展示 draft]
  H --> I{用户}
  I -->|应用草案| J[POST review/apply-draft]
  I -->|跳过草案| K[POST ack-review]
  J --> L[POST review/continue-search]
  K --> M[advance workflow]
  L --> N[返回 searching]
  M --> N
```

#### 4.2.4 Leaderboard / 实验对比

```mermaid
flowchart TD
  A[Runs 详情] --> B[Experiments 主区]
  B --> C[表格默认: 按 score 降序]
  C --> D[用户勾选 2-8 条 run]
  D --> E[MetricChart 多曲线对比]
  E --> F[可选: 按 round 分组着色]
  F --> G[点击行 → 侧栏 Run 详情]
  G --> H[训练代码 / 日志 / MOG 节点]
```

#### 4.2.5 导出模型（Deploy）

```mermaid
flowchart TD
  A[workflow: final_eval / completed] --> B[Artifacts > Summary]
  B --> C[展示 best experiment + bundle 路径]
  C --> D[导出 activity.log]
  D --> E[下载 model_bundle 说明]
  E --> F{P2: 注册端点}
  F --> G[POST registry 或复制部署命令]
```

---

## 5. 视觉与交互方向（Visual / IX）

### 5.1 设计语言关键词

**专业、冷静、数据优先** — 对齐 SwanLab 的「实验仪表盘」而非消费级 SaaS 圆角糖果色。Agent 元素用次要紫色点缀（`accent-agent` 已存在）。

### 5.2 字体

| 用途 | 栈 | 备注 |
|------|-----|------|
| UI | `Inter` + `Noto Sans SC` + 系统中文 | 已用于 `tokens.css`，保留 |
| 代码/日志 | `JetBrains Mono` / `Cascadia Code` | 替换纯 `pre` 默认等宽 |
| 数字/KPI | `Inter` tabular-nums (`font-feature-settings: "tnum"`) | 得分列对齐 |

### 5.3 色彩 Token（扩展建议）

在现有 `tokens.css` 基础上增加语义层级（示例值，实现时写入 CSS variables）：

**Light**

| Token | 值 | 用途 |
|-------|-----|------|
| `--bg-app` | `#f8fafc` | 保留 |
| `--bg-sidebar` | `#ffffff` | 侧栏与内容对比（SwanLab 偏白侧栏） |
| `--accent` | `#2563eb` | 主操作 |
| `--accent-agent` | `#7c3aed` | Agent/LLM 相关 |
| `--stage-active` | `#0ea5e9` | StageTimeline 当前阶段 |
| `--run-succeeded` | `#15803d` | 表格状态 |
| `--run-failed` | `#dc2626` | |
| `--run-running` | `#2563eb` pulse | 训练中行高亮 |

**Dark** — 保持现有 `#0c0c0c` 基底；提高 `--border` 对比度至 `#333` 以利表格分隔。

### 5.4 间距与栅格

- **8px 基准栅格**：`4 / 8 / 12 / 16 / 24 / 32 / 48`。
- **内容最大宽度**：`1280px`（Overview），`1440px`（Experiments 双栏）。
- **Run 侧栏默认宽度**：`280px`，可拖曳 `240–420px`（localStorage 持久化）。

### 5.5 核心组件规格

#### RunCard（列表项）

```text
┌────────────────────────────────────────────┐
│ ● Churn v1                    [searching]  │
│ proj_a1b2c3 · 2h前 · 预算 ████░░ 12/20   │
│ 最优 0.8421 · 运行中 2 · 失败 1            │
└────────────────────────────────────────────┘
```

- 状态色点 + `WF_LABELS` 文案（复用 `history.js`）。
- 悬停：快速操作「打开」「删除」「复制 ID」。

#### MetricChart

- P0：增强 SVG（图例、hover tooltip、多 series）。
- P1：可选 **ECharts** 或 **uPlot**（轻量）用于缩放/brushing。
- 支持「按实验 ID」「按 round」两种 X 轴模式。

#### StageTimeline

- 水平步骤：`init → task_define → baselining → searching → task_review → final_eval → completed`。
- 当前阶段脉冲；`task_review` 显示徽章数量。
- 数据源：`workflow_state` + `agent-loop/rounds` 最新 phase。

#### CodeDiffPanel

- 左：选中 run 的 `model.py` / `train.py`（来自 training-code API）。
- 右：与上一轮 best 或父实验 diff（P2 需后端 `diff` 或前端 diff 库）。
- P0：仅语法高亮（Prism/highlight.js 单文件）。

#### ChatReviewDrawer

- 右侧 `400px` 抽屉，可钉住；移动端全屏 overlay。
- 消息气泡 + 草案 JSON 折叠块。
- 底栏：应用草案 / 继续搜索（与 API 一致）。

### 5.6 交互模式（IX Patterns）

| 场景 | 模式 |
|------|------|
| **Loading** | 骨架屏（表格 5 行、图表灰块）；>3s 显示「仍在加载」+ 取消 |
| **Empty** | 插画 + 主 CTA（如「创建第一个 Run」）；Dashboard/Experiments 分级 |
| **Error** | 内联 Alert（可重试）；Toast 仅用于非阻塞成功 |
| **实时更新** | P0 保持轮询但**合并请求**（单 endpoint `GET .../ui-snapshot` P1）；P2 `WebSocket /ws/projects/{id}` 推送 log chunk + progress |
| **多任务** | 侧栏「固定」最多 3 个 Run；切换不丢日志 offset（按 session 存 sessionStorage） |
| **键盘** | `⌘K` 命令面板：跳转 Run、advance、停止 |
| **移动端** | P2：只读 Dashboard + Runs 列表 + 日志查看；创建与 Review 建议桌面 |

---

## 6. 线框（Wireframes）

### 6.1 Dashboard

```text
+------------------------------------------------------------------+
| Dashboard                                        [+ 新建 Run]     |
+------------------------------------------------------------------+
| [进行中 3]  [今日失败 1]  [全局最优 ↑ 0.91]                       |
+------------------------------------------------------------------+
| 最近 Run                                                          |
| +----------------+ +----------------+ +----------------+          |
| | RunCard        | | RunCard        | | RunCard        |          |
| +----------------+ +----------------+ +----------------+          |
| 需要关注                                                          |
| ! proj_xyz  task_review 等待确认                          [打开]  |
+------------------------------------------------------------------+
```

### 6.2 Run 详情（Experiments 视图）

```text
+--------+----------------------------------------------------------+
| Run    |  Churn v1  >  Experiments          [Overview][Review]... |
| Sidebar|  [Filter] [Sort: score] [Columns]                      |
|        |  +----------------------------------------------------+ |
| ● Run1 |  | □ | eid    | runner | status    | score  | round   | |
| ○ Run2 |  | ☑ | exp_12 | nn     | succeeded | 0.8421 | r3      | |
|        |  +----------------------------------------------------+ |
|        |  +---------------- MetricChart ---------------------+ |
|        |  | ~~~ multi-run primary_score ~~~~~~~~~~~~~~~~~~~~  | |
|        |  +---------------------------------------------------+ |
+--------+----------------------------------------------------------+
```

### 6.3 Review + Drawer

```text
+---------------------------+------------------+
| 质疑 #1 #2 #3             | Review Chat      |
| [展开详情]                | User: 加大隐藏层  |
|                           | AI: 草案已更新    |
|                           | [草案 JSON]      |
|                           | [应用并继续搜索]  |
+---------------------------+------------------+
```

---

## 7. 前端实现方案（Technical Proposal）

### 7.1 技术选型建议

| 方案 | 优点 | 缺点 | 建议 |
|------|------|------|------|
| **A. 延续 Vanilla + ES modules** | 零构建、与现网一致、CP-D 已交付 | `history.js` 难拆、组件化弱 | **P0–P1 首选** |
| **B. Vite + Vue 3** | 单文件组件、Pinia、生态（ECharts） | 引入构建链、测试/部署变更 | **P1 末或 P2**，若团队熟悉 Vue |
| **C. Vite + React** | 同上 | 与 Python 团队栈可能不一致 | 非首选 |

**结论**：**P0 在现有仓库内模块化 Vanilla**（拆 `history/` 目录 + Web Components 或轻量 `createElement` 工厂）；**P1 评估 Vite+Vue** 仅当组件数 >30 且需 Design System 时迁移。理由：当前 FastAPI 静态托管、无 `package.json`；大改构建风险高于 UX 收益。

### 7.2 目录结构（目标）

```text
static/
  index.html              # 壳层精简
  styles/
    tokens.css
    shell.css
    components/
  js/
    app/
      router.js
      api.js
      store/              # 轻量 store：currentRunId, uiSnapshot
    pages/
      dashboard.js
      projects.js
      run-detail/
        overview.js
        experiments.js
        review.js
        artifacts.js
        logs.js
        traces.js
    components/
      RunCard.js
      MetricChart.js
      StageTimeline.js
      CodePanel.js
      ChatReviewDrawer.js
      DataTable.js
```

### 7.3 路由（升级为 History API，保留 Hash 回退）

```javascript
// 目标路径（browser history）
/                          → redirect /dashboard
/dashboard
/projects                  → 列表 + 新建向导
/projects/new              → 原 workspace 表单
/runs                      → 原 history 列表
/runs/:sessionId           → 默认 overview
/runs/:sessionId/experiments
/runs/:sessionId/review
/runs/:sessionId/logs
/runs/:sessionId/traces
/runs/:sessionId/artifacts
/model-zoo                 → P1
/data
/settings
```

`app.py`：`@app.get("/{full_path:path}")` 回退 `index.html`（SPA fallback）。

### 7.4 状态管理

| 状态 | 存储 | 说明 |
|------|------|------|
| `currentRunId` | URL param | SSOT |
| `uiSnapshot` | 内存 + 3s poll | 聚合 `session` + `progress` + `active job` |
| `logOffsets[runId]` | sessionStorage | 按 Run 隔离 |
| `pinnedRuns` | localStorage | 侧栏固定 |
| `theme` | localStorage | 已有 `theme.js` |
| `sidebarWidth` | localStorage | 可调侧栏 |

**P1 后端可选**：`GET /api/projects/{id}/ui-snapshot` 减少 5+ 轮询为 1。

### 7.5 页面 ↔ 组件 ↔ API（清单）

| Page | Components | APIs |
|------|------------|------|
| Dashboard | RunCard, AlertBanner | `GET /api/sessions` |
| Projects/new | 原 Workspace 表单 | sessions POST*, intent*, task-spec |
| Runs/list | RunCard, FilterBar | `GET /api/sessions` |
| Runs/detail/overview | StageTimeline, ExecutionPanel, ActionBar | session, progress, advance, run-search, agent-loop |
| Runs/detail/experiments | DataTable, MetricChart, MogGraph | experiments, experiment-graph, rounds |
| Runs/detail/review | ChallengeList, ChatReviewDrawer | challenge, review/* |
| Runs/detail/logs | LogViewer×2 | runs/.../logs, sessions/.../logs |
| Runs/detail/traces | TraceTimeline | llm-traces |
| Runs/detail/artifacts | CodePanel, SpecViewer | training-code, task_spec, manifest |
| Data | DatasourceTable | datasources |
| Settings | ConfigForm (read-only) | 静态或 `GET /api/config` P1 |

### 7.6 与后端协同（非 UI）

| 需求 | 优先级 | 说明 |
|------|--------|------|
| `ui-snapshot` 聚合 API | P1 | 降低轮询 |
| WebSocket 日志流 | P2 | 替代 1.5s log poll |
| Model Zoo `GET /api/model-zoo/templates` | P1 | 对齐 MODEL_ZOO_PLAN |
| Experiment diff API | P2 | CodeDiffPanel |

---

## 8. 分阶段 rollout

### P0 — 快速见效（1–2 周）

- [x] 新 **App Shell**：侧栏 Dashboard / 新建 Run / Runs / 数据 / 设置；顶栏 Run 切换器
- [x] 详情页 **Tab 重组**：Overview · Experiments · Review · Artifacts · Logs · Traces
- [x] 去掉 Overview 重复 Review 按钮；审查横幅引导至 Review Tab
- [x] `shell.css` + Dashboard / Data / Settings 页
- [x] 训练日志轮询仅在 Overview / Logs Tab 激活
- [x] 组件化拆分（`static/js/components/*` + `store/ui_store.js`）
- [x] `tokens.css` 阶段色 / JetBrains Mono

### P1 — 核心页重写（3–5 周）

- [x] **Experiments** 表格（`ExperimentTable.js`：排序/筛选/列/多选）
- [x] **MetricChart**（ECharts 多曲线 + 轮次/X 轴模式）
- [x] **StageTimeline** + workflow 管道
- [x] **ChatReviewDrawer** + **CodePanel**（Prism）
- [x] SPA 路径 + **`GET /api/projects/{id}/ui-snapshot`**
- [x] Dashboard / Projects 列表 / Model Zoo 页

### P2 — 打磨（持续）

- [ ] Vite+Vue 全量迁移（保留为可选；当前 Vanilla 组件化）
- [x] **WebSocket** 训练日志、`ECharts`、`Diff`（jsdiff）
- [x] Model Zoo UI、**DeployWizard**
- [x] **⌘K 命令面板**、卡片入场动画、**移动端**只读优化

---

## 9. 可访问性与国际化

- 所有状态不只靠颜色：图标 + 文案（`STATUS_LABELS` 已有）。
- `aria-live="polite"` 用于训练日志区（已有 `role="status"` banner，扩展到 log panel）。
- 文案 i18n：P2 抽 `locales/zh-CN.json`；MVP 保持中文为主。

---

## 10. 验收标准（Definition of Done）

| 指标 | 目标 |
|------|------|
| 新用户创建到 Overview | ≤5 次点击，全程有进度反馈 |
| 搜索中查看得分趋势 | Experiments 页 ≤2 次点击，无需切 8 Tab |
| Review 完成继续搜索 | 单一入口，无重复按钮困惑 |
| 首屏 LCP | 静态资源 <200KB gzip（不含字体） |
| 详情页轮询 | ≤1 个全局 timer（P0）；P1 snapshot 单次请求 |

---

## 11. 附录：现状路由与文件索引

| Hash 路由 | DOM / JS |
|-----------|----------|
| `#/workspace` | `#page-workspace`, `workspace.js` |
| `#/history` | `#history-list-view`, `history.loadList` |
| `#/history/{id}?tab=` | `#history-detail-view`, `history.switchTab` |
| `#/reasoning/{id}` | 重定向至 `history` + `tab=llm`（`main.js`） |

---

## 12. 修订记录

| 日期 | 说明 |
|------|------|
| 2026-05-27 | 初版：现状审计 + SwanLab 参考 + IA/流程/设计系统/实现/分期 |
