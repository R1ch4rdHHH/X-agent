# 审查模块（Task Review / M5b）状态机与 UI 设计

> 与 `docs/TRAINING_FLOW_STATE_MACHINE.md` 衔接：基线完成 → **task_review** → 用户确认 → **searching**。

---

## 1. 问题回顾（用户侧现象）

| 现象 | 根因 |
|------|------|
| 进入审查阶段，页面只有「刷新质疑 / 确认并继续」，**没有质疑正文** | 基线结束时 `challenge_task()` 已写 `reports/task_challenge_*.json`，但 **GET session 未返回**；前端 **未自动加载** |
| 点击「确认并继续」提示 **已有任务进行中** | `ack-review` 走 `RunController.post` → `beginSubmit` 阻塞；且 `advance_workflow` 在 `challenge_done=false` 时 **再次调用 LLM**，长时间 `polling` |
| 点两次才进搜索 | 第一次 ack 只做了 `challenge_done=true` 并 `return state`，**同一次请求未处理 `user_ack`** |

---

## 2. 审查域状态机（服务端 SSOT）

### 2.1 工作流状态 `ProjectState.TASK_REVIEW`

```mermaid
stateDiagram-v2
    direction LR

    [*] --> baselining: 训练流程
    baselining --> task_review: 基线全 succeeded\n+ task_review_after_baseline\n→ challenge_task()\n→ challenge_done=true

    task_review --> task_revise: advance 且\nchallenge 未 done\n→ challenge_task\n→ auto_fixable
    task_review --> searching: ack-review\nuser_ack_task_review=true
    task_revise --> searching: spec 已修订\nadvance

    searching --> task_review: 停滞/失败\nforce_task_review

    note right of task_review
      workflow_state.json 字段:
      challenge_report: bool
      challenge_done: bool
      user_ack: bool (可选)
      reports/task_challenge_*.json: 正文
    end note
```

### 2.2 `workflow_state.json` 字段

| 字段 | 含义 |
|------|------|
| `state` | `task_review` |
| `challenge_report` | 曾生成过 M5b 报告（基线进入或手动刷新） |
| `challenge_done` | 已跑过 `challenge_task`，避免 ack 时重复 LLM |
| `user_ack` | 用户已确认（可选，ack 时写入） |
| `force_task_review` | 搜索阶段强制回到审查 |

### 2.3 持久化报告

- 路径：`projects/{id}/reports/task_challenge_{timestamp}.json`
- 内容：`challenges[]`, `auto_fixable`, `proposed_spec_delta`
- **UI 展示以最新一份为准**（`load_latest_challenge_report`）

### 2.4 `advance_workflow` 在 TASK_REVIEW 的逻辑（修复后）

```
1. 若 user_ack_task_review → 直接 transition → searching
2. 否则若 !challenge_done → challenge_task → 设 challenge_done → 可能 task_revise
3. 否则保持 task_review
```

**禁止**：在 ack 请求里先走第 2 步再忽略 `user_ack`（旧 bug）。

---

## 3. UI 任务锁（与审查的关系）

```mermaid
stateDiagram-v2
    direction TB

    state "审查页 idle" as idle
    state "刷新质疑 submitting" as ch
    state "确认审查 submitting" as ack

    idle --> ch: POST /challenge\n(LLM 数秒~数十秒)
    ch --> idle: 完成，写入报告\n渲染列表

    idle --> ack: POST /ack-review\n(不调 LLM，仅改 workflow)
    ack --> idle: → searching\n解锁搜索按钮

    note right of ch
      审查阶段允许刷新质疑
      即使 baselining pending 已清
    end note
```

| 按钮 | 锁定规则 |
|------|----------|
| 刷新质疑 | `workflow=task_review` 时 **不因** 陈旧 pending 锁定 |
| 确认并继续 | **直接** `api(ack-review)`，不走 `RunController.post`，避免假 busy |
| 推进一步 | `task_review` 时通常 **禁用**（用 ack 代替） |
| 内层搜索 | 仅 `searching` / `optimizing` 可用 |

---

## 4. 页面与跳转

### 4.1 进入审查的触发

| 入口 | 后端行为 | UI 应做 |
|------|----------|---------|
| 基线完成 + `advance` / worker 自动 `advance` | `challenge_task` + `transition(TASK_REVIEW, challenge_done=true)` | 自动切 **Review** Tab，展示 `challenge_report` |
| 搜索停滞 `should_task_review` | → `task_review` | 同上 |
| 用户点「刷新质疑」 | `POST /challenge` | 更新列表，停留 Review Tab |

### 4.2 路由与 Tab

- 会话：`#/history/{session_id}?tab=review`
- **进入 `task_review` 且存在报告时，默认打开 Review Tab**（已实现 `loadDetail` → `switchTab('review')`）

### 4.3 布局示意

```
┌─ 会话详情 ─────────────────────────────────────────────┐
│ 流水线: … → 基线实验 → [任务审查] → 内层搜索 → …          │
├──────────────────────────────────────────────────────┤
│ Tab: 控制台 | … | [Review] | …                         │
├─ Review 面板 ──────────────────────────────────────────┤
│  ┌─ 质疑列表 (hist-challenge-list) ─────────────────┐ │
│  │ [high] 描述…                                      │ │
│  │       建议…                                         │ │
│  │ [medium] …                                          │ │
│  └───────────────────────────────────────────────────┘ │
│  建议 Spec 变更 (proposed_spec_delta, 可选)              │
│  [刷新质疑]  [确认并继续搜索]  ← 主路径                  │
└──────────────────────────────────────────────────────┘
│ 控制台仍保留副本按钮（hist-review-actions）              │
└──────────────────────────────────────────────────────┘
```

### 4.4 用户主路径（推荐）

```mermaid
flowchart TD
    A[基线 2/2 完成] --> B[工作流 → task_review]
    B --> C[自动打开 Review Tab]
    C --> D{challenge_report 有内容?}
    D -->|是| E[阅读质疑 + Spec 建议]
    D -->|否| F[点 刷新质疑]
    F --> E
    E --> G[点 确认并继续搜索]
    G --> H[workflow → searching]
    H --> I[可用 内层搜索 / 自动搜索]
```

---

## 5. API 契约

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/sessions/{id}` | 含 `challenge_report`, `review.{challenge_done, challenge_ready}` |
| GET | `/api/projects/{id}/challenge/latest` | 仅最新报告（404=尚未生成） |
| POST | `/api/projects/{id}/challenge` | 重新生成 + 进入/保持 task_review |
| POST | `/api/projects/{id}/ack-review` | **清 pending** → `advance(user_ack=True)` → searching |

---

## 6. 与训练状态机的关系

```mermaid
flowchart LR
    subgraph train["训练层"]
        BL[基线实验 succeeded]
    end
    subgraph review["审查层"]
        CH[challenge_task 写 reports]
        UI[Review Tab 展示]
        ACK[ack-review]
    end
    subgraph search["搜索层"]
        RS[run_search / auto_search]
    end
    BL --> CH --> UI --> ACK --> RS
```

- 审查阶段 **不应** 有 `experiments.active > 0`（除非用户手动又跑了训练）
- `pending_task.type=baselining` 必须在基线 worker 结束时 **clear**，否则误锁（见训练文档）

---

## 7. 修复清单（已实现）

- [x] 基线进入 `task_review` 时设置 `challenge_done=true`
- [x] `ack-review` 优先处理 `user_ack`，不再触发二次 LLM
- [x] `get_session_detail` 返回 `challenge_report`
- [x] 前端 `applyChallengeReport` + 自动 `switchTab('review')`
- [x] `ackReview` 直连 API，避免「任务进行中」
- [x] `GET /challenge/latest` 供单独拉取

---

## 8. 回归测试

```bash
pytest tests/unit/test_challenge_e.py tests/unit/test_task_review_flow.py -q
```

---

## 9. 相关代码

| 模块 | 路径 |
|------|------|
| M5b 质疑 | `src/xagent/m5_reflection/challenge.py` |
| 工作流 | `src/xagent/m11_workflow/engine.py` |
| API | `src/xagent/web/app.py` |
| Session 聚合 | `src/xagent/web/sessions.py` |
| 前端 | `static/js/history.js`, `session_utils.js` |
