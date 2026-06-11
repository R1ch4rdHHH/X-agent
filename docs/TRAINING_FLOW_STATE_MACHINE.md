# X-Agent 训练流程状态机与 UI 交互规划

> 版本：与当前代码（`m11_workflow` / `baseline_jobs` / `ui_state` / `history.js`）对齐。  
> 维护：修改工作流、pending、基线、前端锁定时，同步更新本文与 `.cursor/rules/state-machine-review.mdc`。

---

## 1. 三层状态（不要混为一谈）

| 层级 | 存储位置 | 职责 |
|------|----------|------|
| **A. 工作流** `ProjectState` | `projects/{id}/workflow_state.json` | 实验阶段：定义任务 → 基线 → 审查 → 搜索 → 完成 |
| **B. 训练运行** `Experiment.status` | M10 Parquet `experiments/` | 单次训练：`queued` → `running` → `succeeded` / `failed_*` |
| **C. UI 任务锁** `pending_task` + 浏览器 `TaskState` | `ui_state.json` + `localStorage` | 防止重复点击；展示「任务进行中」 |

**原则**：A 决定「能点什么大按钮」；B 决定「日志/进度条」；C 是短期锁，**服务端 `pending_task` 为权威**，本地 `TaskState` 仅辅助刷新恢复。

---

## 2. 工作流状态机（M11 `ProjectState`）

```mermaid
stateDiagram-v2
    direction LR

    [*] --> init
    init --> task_define: advance\n(无 task_spec)
    init --> baselining: advance\n(有 task_spec)\n_enter_baselining

    task_define --> baselining: advance\n(有 task_spec)\n_enter_baselining

    baselining --> baselining: advance\n基线未完成\nensure_baseline_run
    baselining --> task_review: advance\n基线完成 + task_review_after_baseline
    baselining --> searching: advance\n基线完成\n(跳过审查或 auto-fix)

    task_review --> task_revise: challenge\nauto_fixable
    task_review --> searching: ack-review\n用户确认
    task_revise --> searching: advance\n(有修订后 spec)

    searching --> searching: run_search / advance\nrun_one_round
    searching --> optimizing: (内层逻辑，同 searching 入口)
    optimizing --> searching: run_one_round
    searching --> task_review: 停滞/失败过多\nshould_task_review

    searching --> final_eval: (配置/流程进入)
    final_eval --> completed: advance\n注册最终模型

    completed --> [*]
    paused --> [*]
```

### 2.1 各状态含义与后端入口

| 状态 | 含义 | 典型触发 |
|------|------|----------|
| `init` | 会话已建，未定型 | 创建会话 |
| `task_define` | 等待/生成 Task Spec | `advance` 无 spec |
| `baselining` | Manifest 基线训练中 | `_enter_baselining` / `advance` |
| `task_review` | 基线后质疑审查 | `challenge_task` |
| `task_revise` | 自动修订 Spec | `apply_auto_fix` |
| `searching` / `optimizing` | 内层 Agent 搜索 | `run_search` / `advance` |
| `final_eval` | 终评 | 工作流配置 |
| `completed` | 结束 | 终评完成 |

### 2.2 进入基线的必要条件（易漏）

`advance` 到 `baselining` 时必须同时：

1. `ensure_manifest_for_project`（LLM 或默认模板）
2. `ensure_baseline_run`（后台 worker + 真实子进程）

只改 `workflow_state.json` 而不 `ensure_baseline_run` → 清单「待运行」、无日志。

---

## 3. 单次训练状态机（M7/M8 Experiment）

```mermaid
stateDiagram-v2
    [*] --> queued: enqueue_experiment
    queued --> running: run_experiment_sync\nupdate status
    running --> succeeded: returncode=0
    running --> failed_error: 非零退出/异常
    running --> failed_oom: stderr 含 OOM
    running --> failed_error: reconcile_stale\n无进展超时

    succeeded --> [*]
    failed_error --> [*]
    failed_oom --> [*]
```

### 3.1 子进程与日志

- 命令：`conda run -n gpt1 --no-capture-output python -u …`（ML runner 或 bundle `train.py`）
- 日志：`artifacts/{experiment_id}/logs.txt`（流式追加）
- 进度：`artifacts/{experiment_id}/progress.json`（解析 `XAGENT_PROGRESS` / tqdm）
- 并行：Manifest 中**未完成**的基线可由 `baseline_max_parallel`（默认 2）并行起多个子进程

### 3.2 基线完成判定（Manifest 维度）

对每个 `manifest.baselines[]` 项：

- 存在 `params.is_baseline` + `baseline_name` 匹配的实验
- **取最优状态**：`succeeded` > `running` > `queued` > `failed_*`（避免先匹配失败 run 导致永远 0/2）
- `done` = 该条状态为 `succeeded`
- 全部 `done` → `_baselines_done` → 工作流可离开 `baselining`

---

## 4. UI 任务锁状态机（pending + RunController）

```mermaid
stateDiagram-v2
    direction TB

    state "服务端 ui_state.json" as SS {
        [*] --> no_pending
        no_pending --> pending: set_pending_task\n(advance/run_search/baseline worker)
        pending --> no_pending: clear_pending_task\nreconcile / worker finally
    }

    state "浏览器 RunController.mode" as FE {
        [*] --> idle
        idle --> submitting: beginSubmit
        submitting --> polling: endSubmit ok
        polling --> idle: reconcile\n服务端无 pending
        idle --> background: auto_search job
        background --> idle: job terminal / cancel
        any --> cancelling: 停止
        cancelling --> idle: cancel API 完成
    }
```

### 4.1 `pending_task.type` 一览

| type | phase（常见） | 谁写入 | 谁清除 |
|------|----------------|--------|--------|
| `advance` | `llm` / `baselining` | `POST /advance` | advance 结束 / reconcile |
| `baselining` | `baselining` | `baseline_jobs` worker | worker `finally` |
| `run_search` | `propose`…`reflect` | `run_search` API | `finish_pending_task` |
| `auto_search` | — | background job | job 结束 / cancel |
| `create_session` | — | 创建会话 | 创建完成 |

### 4.2 按钮锁定规则（`History.isLocked` / `is_task_locked`）

**锁定（不可点「推进一步/搜索」）当：**

- `RunController.isBusy`（submitting / polling / background / cancelling）
- 或存在 `pending_task`，且**不是**「基线假死」例外

**基线假死例外（已修复，须保持）：**

- `pending.type/phase === baselining`
- 且 `baseline_running === false`
- 且 `experiments.active === 0`
- 且基线未全部 `succeeded`  
→ **不锁**，允许用户点「推进一步」或等自动 `ensure_baseline_run`

---

## 5. 页面路由与跳转

### 5.1 顶层路由（Hash SPA）

| Hash | 页面 | 说明 |
|------|------|------|
| `#/workspace` | 工作台 | 上传数据、创建会话 |
| `#/history` | 实验库列表 | 进行中 / 已完成 Tab |
| `#/history/{session_id}?tab=…` | 会话详情 | 控制台与各子 Tab |

```mermaid
flowchart LR
    WS[工作台 /workspace]
    LIST[实验库 /history]
    DETAIL[会话详情 /history/proj_xxx]

    WS -->|创建成功| DETAIL
    WS -->|历史入口| LIST
    LIST -->|点击卡片| DETAIL
    DETAIL -->|← 返回列表| LIST
```

### 5.2 会话详情 Tab（`?tab=`）

| tab | 面板 ID | 主要内容 |
|-----|---------|----------|
| `console`（默认） | `hist-tab-console` | 流水线、基线清单、当前任务、训练日志、操作按钮 |
| `training-code` | `hist-tab-training-code` | 当前 run 的 `train.py` / runner 源码 |
| `search` | `hist-tab-search` | 预算、MOG、轮次 |
| `review` | `hist-tab-review` | 质疑列表、确认继续 |
| `summary` | `hist-tab-summary` | 总结 |
| `llm` | `hist-tab-llm` | LLM traces |
| `manifest` | `hist-tab-manifest` | Initial Search Manifest |
| `config` | `hist-tab-config` | Task Spec 等 |

**跳转方式：**

- 点击 Tab 按钮 → `Router.goSession(id, tab)` → hash 变化 → `loadDetail` 保持轮询
- 基线摘要「Initial Search Manifest」→ `tab=manifest`
- 「训练代码」按钮 → `tab=training-code`
- 训练表「日志/代码」→ 切 Tab 或打开日志轮询

---

## 6. UI 控件 → API → 状态变化（主路径）

```mermaid
sequenceDiagram
    participant U as 用户
    participant UI as History / RunController
    participant API as FastAPI
    participant M11 as workflow_state.json
    participant BL as baseline_jobs worker
    participant M8 as conda 子进程

  Note over U,M8: 路径 A — 创建会话
    U->>UI: 工作台「创建实验」
    UI->>API: POST /sessions/from-datasource|from-path
    API->>M11: init / task_define
    UI->>UI: Router → /history/{id}?tab=console

  Note over U,M8: 路径 B — 推进一步（进入/继续基线）
    U->>UI: 「推进一步」
    UI->>API: POST /advance (若未 locked)
    API->>M11: advance_workflow
  alt TASK_DEFINE / INIT + 有 spec
    M11->>M11: BASELINING
    API->>BL: ensure_baseline_run
    BL->>BL: set_pending baselining
    BL->>M8: 并行/串行 enqueue_and_run
    M8-->>UI: logs/progress 轮询 GET .../runs/{id}/logs
    BL->>BL: clear_pending
  end

  Note over U,M8: 路径 C — 内层搜索
    U->>UI: 「运行内层搜索」/「自动搜索」
    UI->>API: POST /run-search | /agent-loop/auto
    API->>API: agent_loop run_one_round / background job
    API->>M8: 编译 bundle + train.py

  Note over U,M8: 路径 D — 审查
    U->>UI: 「刷新质疑」
    UI->>API: POST /challenge
    U->>UI: 「确认并继续」
    UI->>API: POST /ack-review → advance

  Note over U,M8: 路径 E — 停止
    U->>UI: 「停止」
    UI->>API: POST /tasks/cancel
    API->>API: release_baseline_worker + clear_pending
    UI->>UI: RunController idle, TaskState.clear
```

### 6.1 控制台按钮速查

| 按钮 | API | 工作流前置 | 副作用 |
|------|-----|------------|--------|
| 推进一步 | `POST /api/projects/{id}/advance` | 非 terminal；`!is_task_locked` | 可能进 baselining / review / searching |
| 运行内层搜索（1 轮） | `POST /api/projects/{id}/run-search` | `searching`/`optimizing` | `run_one_round` |
| 自动搜索（多轮） | `POST /api/projects/{id}/agent-loop/auto` | 同上 | background job + `job_id` 轮询 |
| 停止 | `POST /api/projects/{id}/tasks/cancel` | — | 清 pending、释放 baseline worker |
| 刷新 | `GET /api/sessions/{id}` | — | 全量 `loadDetail` |
| 刷新质疑 | `POST /api/projects/{id}/challenge` | `task_review` | 切到 review Tab |
| 确认并继续搜索 | `POST /api/projects/{id}/ack-review` | `task_review` | → `searching` |
| 训练代码 | `GET .../runs/{id}/training-code` | 有 active run | Tab `training-code` |

### 6.2 自动刷新

- 勾选「自动刷新」→ 定时 `loadDetail` → `get_project_progress` 内：
  - `reconcile_stale_experiments`
  - `BASELINING` 且未完成 → `ensure_baseline_run`
- 有 active run → `startLogPoll` → `GET .../runs/{id}/logs?offset=`

---

## 7. 端到端训练流程（推荐操作顺序）

```mermaid
flowchart TB
    subgraph P1["阶段 1：建会话"]
        A1[工作台上传 CSV] --> A2[创建实验]
        A2 --> A3[进入会话详情 console]
    end

    subgraph P2["阶段 2：任务定义"]
        A3 --> B1{有 task_spec?}
        B1 -->|否| B2[推进一步 → task_define\nLLM 生成 spec]
        B2 --> B3[再推进一步]
        B1 -->|是| B3
    end

    subgraph P3["阶段 3：基线"]
        B3 --> C1[workflow: baselining\nensure_baseline_run]
        C1 --> C2[ML + NN 子进程\n并行最多 2]
        C2 --> C3{manifest 基线全 succeeded?}
        C3 -->|否| C4[失败项自动重试\n刷新/推进一步]
        C4 --> C1
        C3 -->|是| C5[advance → review 或 searching]
    end

    subgraph P4["阶段 4：搜索"]
        C5 --> D1[运行内层搜索 / 自动搜索]
        D1 --> D2[Propose→Modify→Execute→Train→Reflect]
        D2 --> D1
    end

    subgraph P5["阶段 5：结束"]
        D2 --> E1[final_eval → completed]
    end

    P1 --> P2 --> P3 --> P4 --> P5
```

---

## 8. 已遇到问题与解法（Bug 手册）

| # | 现象 | 根因 | 解法（代码/操作） |
|---|------|------|-------------------|
| 1 | 基线清单「待运行」，无日志 | 只 `transition(BASELINING)`，未 `ensure_baseline_run` | `_enter_baselining` 与 `advance` 均调用；刷新 progress 自动拉起 |
| 2 | 点「推进一步」500 | FastAPI 返回类型声明过窄 | `advance` 返回 `dict[str, Any]` |
| 3 | 基线显示 0/2，实际 ML 已成功 | `_baseline_progress` 先匹配到失败 run | 按状态优先级选最佳实验 |
| 4 | 日志只有 conda 行，无 tqdm | 子进程被杀/缓冲；僵尸 `running` | `python -u`；`reconcile_stale_experiments`；手动刷新 |
| 5 | 同一日志重复 3 段 | 摘要 + offset=0 轮询重复追加 | 设 `_trainLogOffset = logs.training.length` |
| 6 | 训练完了仍「任务进行中」 | `pending` 未 clear 或 workflow 未推进 | worker `finally` clear；`_baselines_done` 后 `advance_workflow` |
| 7 | 第二次点击 409 | 陈旧 `pending` + `is_task_locked` | reconcile；基线假死不锁；停止按钮清 pending |
| 8 | 页面按钮全灰，无法操作 | 本地 `TaskState` 假 pending；`RunController.polling` | 服务端无 pending 时 `TaskState.clear`；reconcile 释放 polling |
| 9 | Manifest 点进去 not found | 未生成 manifest 文件 | `ensure_manifest_for_project`；GET manifest 自动创建 |
| 10 | LLM 基线格式错，不训练 | manifest 仅 `model_name` | `normalize_manifest` + 强化 prompt |
| 11 | 两基线串行很慢 | `_run_baselining` 同步 for 循环 | `ThreadPoolExecutor` + `baseline_max_parallel` |
| 12 | 失败后不重试 NN | worker 已退出；无自动 ensure | `get_project_progress` / reconcile 调 `ensure_baseline_run`；只跑未完成项 |
| 13 | 停止无效 | baseline `_running` 未释放 | `release_baseline_worker` on cancel |
| 14 | 后端重启后 run 永远 running | 线程被杀，DB 未更新 | stale reconcile 标 `failed_error`；再 ensure 重跑 |

### 8.1 用户自救（不改代码）

1. **硬刷新**浏览器（清前端缓存态）  
2. 点 **「停止」** → 再 **「推进一步」**  
3. 勾选 **自动刷新**，看基线 1/2 → 2/2  
4. 仍卡住：看 `artifacts/*/logs.txt` 与 `workflow_state.json`，把 `proj_*` 发给维护者  

### 8.2 开发回归清单

- [ ] 新建会话 → 推进一步 → 出现 ≥1 训练 run + 日志滚动  
- [ ] 刷新页面后按钮与 `pending` 一致  
- [ ] 杀子进程后 5–10 分钟内 stale 失败并可重试  
- [ ] ML 失败 + ML 成功同名基线 → 进度显示 1/2 而非 0/2  
- [ ] `pytest tests/unit/test_pending_task_reconcile.py test_baseline_progress.py`  

---

## 9. UI 布局与信息架构（示意）

```
┌─────────────────────────────────────────────────────────────────┐
│ 顶栏：主题 │ 工作台 │ 实验库                                      │
├─────────────────────────────────────────────────────────────────┤
│ 实验库列表 #/history                                             │
│  [进行中|已完成]  刷新                                            │
│  ┌─ session card ─────────────────────────────────────────────┐ │
│  │ 名称 · baselining · 预算 · 进行中 N  → 点击进详情            │ │
│  └────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│ 会话详情 #/history/{id}?tab=console                              │
│  ←返回 │ 标题 │ 流水线(init→…→completed)                         │
│  ┌─ 执行区 ───────────────────────────────────────────────────┐ │
│  │ [停止] [训练代码] [刷新]                                     │ │
│  │ 基线: □ xgboost  □ mlp   (0/2)                               │ │
│  │ 当前任务 ████░░  日志(tqdm)                                  │ │
│  │ [推进一步] [内层搜索] [自动搜索]                               │ │
│  └────────────────────────────────────────────────────────────┘ │
│  Tab: 控制台 | 训练代码 | 搜索 | Review | … | Manifest            │
│  ┌─ Tab 内容 ─────────────────────────────────────────────────┐ │
│  │ 训练运行表 / MOG / Manifest JSON / LLM traces …              │ │
│  └────────────────────────────────────────────────────────────┘ │
│  会话 activity.log（底部）                                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 10. 状态存储文件一览

| 文件 | 内容 |
|------|------|
| `workflow_state.json` | `state`, `reason`, `challenge_done`, … |
| `ui_state.json` | `pending_task`, `last_actions` |
| `task_spec.yaml` | 任务定义 |
| `manifest.json` | 基线列表、搜索空间 |
| `artifacts/{eid}/logs.txt` | 子进程 stdout/stderr |
| `artifacts/{eid}/progress.json` | pct / message |
| M10 parquet | 所有 experiment 行 |
| `localStorage` `xagent:ui:{sessionId}` | 前端 mode / 临时 pending |

---

## 11. 后续可演进项（规划，非已实现）

- [ ] 基线失败自动重试次数上限 + UI 展示「重试 2/3」  
- [ ] 显式「重试基线」按钮（不必依赖推进一步）  
- [ ] WebSocket 替代 logs 轮询  
- [ ] 取消时向子进程组发 SIGTERM（而非仅释放 worker 标记）  
- [ ] 工作流状态与 UI 单一 SSE 通道，减少三层状态不一致  

---

## 12. 审查阶段（Task Review）

基线完成后进入 **task_review** 的完整状态机、Review Tab、质疑加载与「确认并继续」逻辑见 **[TASK_REVIEW_STATE_MACHINE.md](./TASK_REVIEW_STATE_MACHINE.md)**。

---

## 13. 相关代码索引

| 模块 | 路径 |
|------|------|
| 工作流 | `src/xagent/m11_workflow/engine.py` |
| 基线后台 | `src/xagent/web/baseline_jobs.py` |
| pending | `src/xagent/web/ui_state.py` |
| 进度聚合 | `src/xagent/web/progress.py` |
| 陈旧 run | `src/xagent/web/experiment_reconcile.py` |
| 执行 | `src/xagent/m8_sandbox/executor.py`, `stream_runner.py` |
| API | `src/xagent/web/app.py` |
| 前端 | `static/js/history.js`, `run_controller.js`, `router.js` |
| 审查规则 | `.cursor/rules/state-machine-review.mdc` |
