# 前端下一阶段规划：交互状态机 · 进度感知 · Agent IDE 视觉

> 在 [`FRONTEND_INTERACTION_REQUIREMENTS.md`](./FRONTEND_INTERACTION_REQUIREMENTS.md) 与 [`FRONTEND_UI_PLAN.md`](./FRONTEND_UI_PLAN.md) 之上，收敛 **P1 交互硬化** 与 **P2 视觉升级**。  
> 现状载体：`src/xagent/web/static/`（Hash SPA + `styles.css` 米色浅色系）。  
> 本文档为 **规划 SSOT**，实现前需少量后端配合（取消/任务 ID）。

---

## 0. 目标与问题陈述

| 痛点 | 现状 | 目标 |
|------|------|------|
| 重复点击 | `_actionBusy` + `TaskState` + `pending_task` 三套并行，刷新后可能不一致 | **单一任务状态机**，按钮级互斥 + 请求去重 |
| 无法终止 | 同步 `run-search`、后台 `agent-loop/run` 无 cancel | **运行中可取消**，清理 pending，可选停训 |
| 进度不直观 | 阶段徽章、日志、预算分散 | **一条 Agent Run 时间线**（工作流 × 轮次 × 实验 × LLM） |
| 视觉偏「表单站」 | 米色 `#f6f6f3`、轻阴影、信息密度低 | **Agent IDE 气质**：深色工作区、高密度、状态色清晰 |

---

## 1. 交互与状态机（P1 — 优先）

### 1.1 设计原则

1. **后端为真**：`workflow_state`、`progress`、`ui_state.pending_task`、M10 `experiments` 仍是 SSOT；前端状态机只做 **投影与防抖**。
2. **一次只允许一个「用户任务」**：`advance` | `run_search` | `auto_search` | `challenge` | `ack_review` 互斥。
3. **取消 ≠ 删数据**：取消 UI 任务只释放锁、停止轮询；已入队实验由用户二次确认是否 `cancel` 训练（后端能力分档）。

### 1.2 前端状态机模型

建议新增 `static/js/run_controller.js`（或 `task_fsm.js`），统一替代 `History._actionBusy` 与分散逻辑：

```text
                    ┌─────────────┐
                    │    IDLE     │
                    └──────┬──────┘
           user action     │
                    ┌──────▼──────┐
                    │  SUBMITTING │  ← 立即 disable 所有主按钮 + 显示取消
                    └──────┬──────┘
              success      │      error
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
   ┌───────────┐    ┌────────────┐    ┌──────────┐
   │ POLLING   │    │ BACKGROUND │    │  FAILED  │
   │ (sync EP) │    │ (job_id)   │    └────┬─────┘
   └─────┬─────┘    └─────┬──────┘         │
         │                │                └──► IDLE
         └────────┬───────┘
                  ▼
            ┌───────────┐
            │ CANCELLING│  ← 用户点「停止」
            └─────┬─────┘
                  ▼
               IDLE
```

**状态字段（单会话 `sessionId`）**

| 字段 | 说明 |
|------|------|
| `mode` | `idle` \| `submitting` \| `polling` \| `background` \| `cancelling` |
| `taskType` | `advance` \| `run_search` \| `auto_search` \| … |
| `jobId` | 后台 `agent-loop/run` 返回 |
| `abortController` | `fetch` 可 abort（同步长请求） |
| `since` | 用于超时提示 |

**与现有组件关系**

- `TaskState`（localStorage）→ 仅作 **刷新恢复**：写入 `mode + taskType + jobId`，进入详情页时 reconcile。
- `History.isLocked()` → 改为 `RunController.isLocked(sessionId)` 单一入口。
- 轮询：`hist-poll` 与 `RunController` 绑定，**CANCELLING 时立即停止** 所有 interval。

### 1.3 防重复点击（具体规则）

| 场景 | 行为 |
|------|------|
| 同一按钮连点 | `submitting` 内忽略；按钮 `pointer-events: none` + `aria-busy="true"` |
| 互斥按钮 | `run-search` 与 `auto-search` 与 `advance` 共享锁；一个亮则全灰 |
| 409 冲突 | 展示 `pending_task.label`，自动进入 `polling` 并同步后端 phase |
| Tab 切换 | 不重置 FSM；离开会话时 `abort` 仅针对 **未完成的 fetch**，不杀后台 job |
| 自动刷新 | `loadDetail(silent=true)` 不触发按钮重绘闪烁（diff patch DOM） |

### 1.4 取消与重启（需后端配合）

**分档实现（建议顺序）**

| 档位 | 能力 | 后端 API（拟） | 前端 |
|------|------|----------------|------|
| **A** | 取消 UI 锁 + 停止 job 轮询 | `POST .../agent-loop/jobs/{id}/cancel` 标记 job `cancelled`；`clear_pending_task` | 「停止搜索」按钮；`background_jobs` 线程检查 flag |
| **B** | 取消进行中的同步 HTTP | 长任务改后台 job（`run-search` 亦异步） | `AbortController` |
| **C** | 终止 queued/running 实验 | `POST .../experiments/{eid}/cancel` 或批量 | 二次确认对话框 |

**重启语义**

- 取消后 → `IDLE`，主按钮恢复；展示 toast「已停止，可重新开始」。
- 若 M10 仍有 `running`：显示 **「训练仍在进行」** 横幅 + 链接到运行表，避免用户误以为已停训（A 档不做 C 时尤其重要）。

### 1.5 进度感知（让用户「一眼看懂」）

**布局：会话详情顶部固定「运行指挥条」`RunCommandBar`**

```text
┌────────────────────────────────────────────────────────────────┐
│ ● SEARCHING   预算 12/50 ████░░   活跃训练 2   [停止] [刷新]    │
├────────────────────────────────────────────────────────────────┤
│ Agent Loop:  Proposer ✓ → Modifier ✓ → Executor ● → Reflector   │
│ 第 3 轮 · 「降低宽度并加强 BN」 · 2/2 实验 succeeded              │
├────────────────────────────────────────────────────────────────┤
│ [展开] 实时日志 · exp_a1f2…  ████████░░ 78%                     │
└────────────────────────────────────────────────────────────────┘
```

**数据映射**

| UI 区块 | 来源 |
|---------|------|
| 工作流徽章 | `workflow_state` + `progress.workflow` |
| 预算条 | `progress.search` |
| Loop 阶段条 | `pending_task.phase` → propose/modify/execute/training/reflect |
| 轮次摘要 | `search_rounds[-1]` 或 `last_round_brief` |
| 实验进度 | `experiments_active` + 当前 `run` 的 `logs?offset` + `progress.json` |
| MOG 迷你图 | `experiment_graph` 缩略（点击进搜索 Tab） |

**列表页增强**（避免 N+1 已有 `last_round_brief`）

- 进行中会话：左侧 **脉动点** + 阶段文案（`Proposer…` / `2 个训练进行中`）。
- 右侧迷你进度：`budget_used/total` 细条。

### 1.6 API / 后端待办（交互依赖）

| 项 | 说明 | 优先级 |
|----|------|--------|
| `POST .../agent-loop/jobs/{id}/cancel` | 协作式取消后台循环 | P1 |
| `ui_state.pending_task.job_id` | 刷新后可恢复后台任务 | P1 |
| `GET .../progress` 增加 `active_run` | 当前 `experiment_id`、phase、pct 聚合 | P1 |
| WebSocket / SSE（可选） | 替代 3s 轮询 | P2 |

---

## 2. UI 升级：对标 Cursor / Claude Code（P2）

### 2.1 参考模式（取其结构，不抄品牌）

| 产品 | 可借鉴 |
|------|--------|
| **Cursor** | 窄侧栏图标导航；主区 **对话/执行居中**；深色底；状态在顶栏； monospace 日志区 |
| **Claude Code** | 终端风输出；步骤感强；低饱和背景 + 高对比正文；少量强调色 |
| **Linear** | 冷灰中性色、锐利 8px 圆角、细边框（浅色备选） |

**X-Agent 定位**：不是通用 IDE，而是 **「实验会话工作台」** — 左侧导航 + **中间执行舞台** + **右侧上下文抽屉**（可选 P2）。

### 2.2 信息架构调整

```text
┌────┬──────────────────────────────────────────┬─────────────┐
│图标│  顶栏：会话名 · 状态 · 停止 · 自动刷新      │  上下文抽屉  │
│侧栏│  ─────────────────────────────────────  │  (可折叠)   │
│    │  RunCommandBar（固定）                    │  · 本轮 brief│
│    │  ┌─────────────────────────────────┐   │  · Directive │
│    │  │ 主舞台：日志 / 时间线 / 图表       │   │  · LLM trace │
│    │  └─────────────────────────────────┘   │  · 实验列表  │
│    │  底栏：主操作（单组，互斥）              │             │
└────┴──────────────────────────────────────────┴─────────────┘
```

- **Tab 收敛**：控制台 = 主舞台；搜索 = 图表+MOG；Review/LLM/配置/Manifest 进抽屉或二级 Tab，减少顶部 7 个平铺按钮。
- **思考链**：侧栏独立路由保留，与会话详情 **同宽时间线** 组件复用。

### 2.3 组件级改造清单

| 组件 | 改造 |
|------|------|
| `RunCommandBar` | 新组件，sticky top |
| `PhaseStepper` | 替代零散 `loop-badge`，带完成/进行中/待办 |
| `LogTerminal` | 深色 `#0d0d0d` 内凹、等宽、行号可选、自动跟随 |
| `ExperimentRow` | 状态点 + score + 耗时；running 行左侧动画条 |
| `SessionCard` | 列表卡片增高信息密度，去掉大面积米色底 |
| `EmptyState` | 插图 + 一句引导 + 主 CTA |
| Toast | 成功/失败/取消 非阻塞反馈 |

### 2.4 排版与密度

- 基础字号 **14px**（IDE 常见），日志 **12px mono**。
- 间距 scale：`4 / 8 / 12 / 16 / 24`。
- 圆角：**6px** 卡片、**4px** 芯片（略小于现 12px，更「工具感」）。
- 阴影：**极少**；靠 1px 边框分层（参考 Cursor）。

---

## 3. 配色方案：弃用米色，改为 Agent 工作区（P2 与交互 P1 可并行）

### 3.1 为何替换

当前 token（`styles.css`）以 **暖灰米色** 为主：

- `--bg-app: #f6f6f3`、`--bg-sidebar: #f1f1ec` → 易显「陈旧 / 未产品化」。
- 与 Agent IDE（冷中性 + 高对比）不一致，图表与状态色对比度不足。

**决策（v0.3 已落地）**：**默认 `theme-light`**（Slate 冷灰，无米色）；顶栏可切换 **`theme-dark`**（Agent IDE 深色）。实现见 `static/styles/tokens.css` + `static/js/theme.js`。

### 3.2 推荐默认主题：`theme-dark`（主）

| Token | 值 | 用途 |
|-------|-----|------|
| `--bg-app` | `#0c0c0c` | 应用底 |
| `--bg-sidebar` | `#111111` | 侧栏 |
| `--bg-surface` | `#181818` | 卡片 |
| `--bg-elevated` | `#1f1f1f` | 悬停/下拉 |
| `--bg-code` | `#0d0d0d` | 日志/终端 |
| `--border` | `#2a2a2a` | 分隔 |
| `--border-strong` | `#3d3d3d` | 聚焦 |
| `--text` | `#ececec` | 正文 |
| `--text-secondary` | `#a1a1a1` | 次要 |
| `--text-muted` | `#6b6b6b` | 禁用/提示 |
| `--accent` | `#6b9eff` | 链接、选中 |
| `--accent-agent` | `#a78bfa` | Agent Loop 阶段高亮（紫） |
| `--primary-bg` | `#e8e8e8` | 主按钮底 |
| `--primary-fg` | `#0c0c0c` | 主按钮字 |
| `--ok` | `#3ecf8e` | succeeded |
| `--warn` | `#f5a623` | queued / baselining |
| `--err` | `#f87171` | failed |
| `--info` | `#6b9eff` | running / info 芯片 |

**语义背景（浅色半透明叠在 surface 上）**

- `--ok-bg: rgba(62, 207, 142, 0.12)`
- `--warn-bg: rgba(245, 166, 35, 0.12)`
- `--err-bg: rgba(248, 113, 113, 0.12)`
- `--info-bg: rgba(107, 158, 255, 0.12)`

### 3.3 备选浅色：`theme-light`（非米色）

| Token | 值 | 说明 |
|-------|-----|------|
| `--bg-app` | `#f8fafc` | Slate-50，**冷白** |
| `--bg-sidebar` | `#f1f5f9` | Slate-100 |
| `--bg-surface` | `#ffffff` | |
| `--border` | `#e2e8f0` | Slate-200 |
| `--text` | `#0f172a` | Slate-900 |
| `--accent` | `#2563eb` | Blue-600 |
| `--accent-agent` | `#7c3aed` | Violet-600 |

> **禁止**再使用 `#f6f6f3`、`#f1f1ec`、`#eeeee8` 等暖米色作为大面积背景。

### 3.4 模块色（思考链 / LLM 时间线）

沿用 FRONTEND_UI_PLAN 思路，在深色底上 **提高饱和度**：

| 模块 | 色条 |
|------|------|
| M1 / M1c | `#6b9eff` |
| M2 | `#a78bfa` |
| M3 / M4 | `#3ecf8e` |
| M5a / M5b | `#f5a623` |
| M6 | `#f472b6` |
| M7 / M8 | `#94a3b8` |

### 3.5 实现方式

1. `styles.css` 拆为 `tokens.css`（`:root` + `[data-theme="dark"]` + `[data-theme="light"]`）。
2. `localStorage xagent:theme`，顶栏 **月亮/太阳** 切换；默认 `light`。
3. `color-scheme: dark light` 同步浏览器滚动条/表单控件。
4. 图表（`charts.js`）线条/网格色从 CSS 变量读取，避免硬编码米色。

### 3.6 验收（视觉）

- [ ] 无大面积米色/奶油色背景
- [ ] 日志区与主背景明显分层（终端感）
- [ ] 状态芯片在 dark 下对比度 ≥ WCAG AA（正文级）
- [ ] 浅色主题截图不发黄（与 Slate 色板对比）

---

## 4. 实施分期

### 已落地（2026-05）

- `theme-light` 默认 + `theme-dark` 切换（`tokens.css` / `theme.js`）
- `RunController` + `Toast` + `RunCommandBar` + `PhaseStepper`
- 后端：`tasks/cancel`、`agent-loop/jobs/{id}/cancel`、`progress.active_run`、`pending_task.job_id`
- 列表会话脉动、停止按钮、训练仍在进行横幅

### Phase 1 — 交互硬化（约 1 周）

1. `RunController` / FSM + 按钮互斥统一  
2. `RunCommandBar` + PhaseStepper + 列表脉动状态  
3. 后台 job `cancel` API + 「停止搜索」  
4. `TaskState` 与后端 `pending_task` 对账（进入详情 reconcile）  
5. Toast + `aria-busy` 无障碍  

**DoD**：连续快速点击不重复发请求；自动搜索可停止；刷新后状态不错乱。

### Phase 2 — 视觉与 IA（约 1–1.5 周）

1. **配色落地**：`theme-dark` 默认 + `theme-light` 切换，删除米色 token  
2. 侧栏图标化、顶栏精简  
3. `LogTerminal` 样式；卡片边框化、减阴影  
4. Tab → 主舞台 + 抽屉（Manifest/Directive/LLM）  
5. 图表配色跟随 token  

**DoD**：内部评审「接近 Agent IDE」；浅色可选且无米色。

### Phase 3 — 体验增强（可选）

1. SSE/WebSocket 推送实验状态  
2. 右侧抽屉常驻 MOG + 当前轮实验  
3. 键盘快捷键（`R` 刷新、`Esc` 取消）  
4. Vite 构建 + CSS 变量热更新（非必须）

---

## 5. 文件.touch 列表（实现时参考）

| 文件 | 变更 |
|------|------|
| `static/js/run_controller.js` | **新建** FSM |
| `static/js/history.js` | 接入 FSM、RunCommandBar |
| `static/js/task_state.js` | 扩展 jobId/mode |
| `static/styles/tokens.css` | **新建** 双主题 |
| `static/styles.css` | 引用 tokens，删米色 |
| `static/index.html` | 顶栏主题切换、指挥条 DOM |
| `web/background_jobs.py` | cancel flag |
| `web/app.py` | cancel 路由 |
| `web/ui_state.py` | pending 带 job_id |

---

## 6. 相关文档

- [FRONTEND_INTERACTION_REQUIREMENTS.md](./FRONTEND_INTERACTION_REQUIREMENTS.md) — 布局与 API 对齐  
- [FRONTEND_UI_PLAN.md](./FRONTEND_UI_PLAN.md) — 三栏 IA（§6.2 暗色描述需以本文 §3 为准更新）  
- [AGENT_SEARCH_LOOP.md](../AGENT_SEARCH_LOOP.md) — Loop 阶段语义  

---

*版本：v0.2 | 含弃用米色配色方案，默认 theme-dark*
