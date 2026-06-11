# 前端交互需求计划（与当前后端架构对齐）

> 本文档在 `docs/development/FRONTEND_UI_PLAN.md` 基础上收敛为**可交付的交互需求**：严格映射现有 M1–M11、会话 API、实验隔离与状态机；并规定**版式**（执行区居中、避免大片空白）。  
> 实现载体：当前 Hash SPA（`src/xagent/web/static/`）或后续 Vite 升级，逻辑一致即可。

---

## 1. 设计原则（与后端一一对应）

| 原则 | 后端事实 | 前端必须做到 |
|------|-----------|--------------|
| **实验 = 会话隔离** | 每个 `proj_*` 对应 `data_lake/projects/{id}/`，含独立 `task_spec`、`workflow_state.json`、M10 实验分区、`session_meta.json`、`activity.log`、`llm_traces.jsonl` | URL、本地状态、轮询均以 **`session_id`（= project_id）** 为唯一上下文；切换实验即清空 UI 缓存（按钮锁、日志 offset 等） |
| **状态机唯一来源** | M11 `ProjectState`：`init` → `task_define` → `baselining` →（`task_review` / `task_revise`）→ `searching` \| `optimizing` → `final_eval` → `completed` \| `paused` | 所有「能否点某按钮」由 **`GET /api/sessions/{id}` 内 `workflow_state` + `progress` + `ui_state`** 推导，禁止前端自创状态 |
| **训练运行 = M10 行** | `experiments.parquet`：`experiment_id`、`runner_type`、`status`、`primary_score`、`directive_id`、`created_at` 等 | 列表/图表/时间轴均以 **M10 行** 为粒度；「一轮内层搜索」= 一次 `run-search` 触发的 **一批** `experiment_id`（后端 `run_inner_loop_step` 返回的列表） |
| **长任务与日志** | M8 流式写 `artifacts/{eid}/logs.txt`、`progress.json`；`GET .../runs/{eid}/logs?offset=` | 执行区只做**增量拉取**与自动滚动；与 `progress.current_task` 联动 |
| **LLM 审计** | `chat_completion` 统一落 `llm_traces.jsonl`；详情接口带 `llm_traces` | 「思考链」页签/侧栏读取 **`llm_traces`**，按时间倒序；可选 `GET /api/sessions/{id}/llm-traces` |

---

## 2. 全局布局（解决「右侧大片空白」）

### 2.1 壳层结构

```
┌──────────┬────────────────────────────────────────────────────────┐
│ 侧栏导航  │  顶栏（面包屑 + session 标识 + 自动刷新开关）              │
│ 固定宽度  ├────────────────────────────────────────────────────────┤
│          │  ┌──────────────────────────────────────────────────┐  │
│ 工作区    │  │ 主内容区：max-width + margin-inline: auto         │  │
│ 实验库    │  │ （整块在视口内水平居中，避免内容贴左、右侧空）     │  │
│ 思考链    │  │                                                   │  │
│          │  │  内层可采用「双栏」但执行面板自身仍 max-width 居中： │  │
│          │  │  ┌─────────────┬─────────────────────────────┐   │  │
│          │  │  │ 状态/配置    │ 「实际执行」卡片区（居中列）    │   │  │
│          │  │  │ 较窄        │ max-width: 42rem; margin: 0 auto│   │  │
│          │  │  └─────────────┴─────────────────────────────┘   │  │
│          │  └──────────────────────────────────────────────────┘  │
└──────────┴────────────────────────────────────────────────────────┘
```

**硬性 UI 规则**

1. **主滚动容器**设置 `max-width: min(1200px, 100% - 2rem)` + `margin-inline: auto`，保证窄屏满宽、宽屏不飘在左上角。  
2. **「实际执行」复合区**（进度条 + tqdm 文本 + 实时日志 + 主操作按钮）：单独包一层 `.execution-panel`，**`max-width: 42rem; margin-inline: auto; width: 100%`**，内部日志 `pre` 与进度条同宽，视觉重心在视口中央偏上（符合「执行框居中」）。  
3. 左侧「状态机 / Task Spec 摘要」若较空，**不要**把执行区拉到全宽；保持执行区最大宽度，左侧用 `minmax` 或折叠为抽屉，避免「右半边全白」。  
4. 图表区与执行区**同宽**（同一 `max-width` 栅格），保证折线/柱状图与日志对齐，不单独占半屏空白。

---

## 3. 路由与信息架构（对齐现有 Hash SPA）

| 路由 | 页面职责 | 主要数据源 |
|------|----------|------------|
| `#/workspace` | 仅**创建新会话**（上传 / 服务器路径 / `datasources`） | `POST /api/sessions*`、`GET /api/datasources` |
| `#/history` | 会话列表（进行中 / 已完成） | `GET /api/sessions` |
| `#/history/{session_id}` | **单会话控制台**：状态机 + 多轮搜索 + Review + 总结 + LLM | `GET /api/sessions/{id}`、`GET/POST /api/projects/{id}/*`、runs 日志增量 |

**禁止**：在「实验库详情」里混用未带 `session_id` 的匿名上下文；所有 `project_id` 路径参数必须等于当前 URL 的 `session_id`。

---

## 4. 模块需求

### 4.1 实验生成（Workspace）

**目标**：创建隔离会话并完成 M1 引导（探针 + Task Spec + 写 `session_meta`）。

| 交互 | 条件 / 校验 | API |
|------|-------------|-----|
| 选择数据源并创建 | 与现有一致：文件 / 路径 / `from-datasource` | `POST /api/sessions` 等 |
| 创建成功 | 返回 `session_id` | 跳转 `#/history/{id}` 或弹成功卡 |
| 失败提示 | 展示后端 `detail` / 500 文案 | 已有 |

**后续增强（不破坏隔离）**：创建完成后只读展示 `task_spec` 摘要（`GET /api/projects/{id}/task_spec`），编辑走 `PUT`（若已实现）。

---

### 4.2 实验查看（History 列表 + 详情）

**列表**

- 仅展示带 `session_meta.json` 的正式会话（与后端 `list_sessions` 一致）。  
- 每行：`display_name`、`workflow_state` 中文映射、`experiments_active`、`budget_used/total`、`best_primary_score`、`current_task.label`（来自 `progress` 摘要字段，若列表接口未带则需扩展 `list_sessions` 或列表页单独轻量 `progress` — **需求**：列表项需要与详情一致的「一句话状态」，后端宜在 `_session_summary` 中嵌入 `current_task` 精简版，避免 N+1）。

**详情（单会话控制台）**

分区建议（**同一 `max-width` 栅格内自上而下**）：

1. **页头**：名称、`session_id`（可复制）、`source`、删除（`DELETE /api/sessions/{id}`）。  
2. **状态机轨道**（只读 + 当前高亮）：数据来自 `progress.workflow.pipeline` + `current_index`。  
3. **执行面板（居中列）**：  
   - `current_task`：主进度条 + ETA + `run_progress`；  
   - 实时日志：`runs/{eid}/logs?offset=` 轮询；  
   - 主按钮：`advance`、`run-search`（与 `ui_state.pending_task`、409 冲突规则一致）。  
4. **训练运行表**：`training_runs`（M10），行内「日志」链到当前 offset 流。  
5. **会话日志**：`activity_log`（尾部）。  
6. **Tab 或折叠**：Task Spec YAML、Manifest（待 `GET manifest`）、LLM 时间线。

---

### 4.3 实验过程状态机与多轮搜索

**状态与按钮可用性（前端推导表）**

| `workflow_state` | 用户主操作 | 后端 API | UI 说明 |
|--------------------|------------|----------|---------|
| `init` | 推进一步 | `POST .../advance` | 若有 Task Spec 则进入 `baselining` |
| `task_define` | 推进一步 | 同上 | 无 Spec 时按钮禁用并提示先完成创建链路 |
| `baselining` | 等待训练完成 / 自动刷新 | 无直接「停止」；展示基线子任务与日志 | `progress.baselines` + 运行中 `run` 日志 |
| `task_review` | 查看质疑、确认继续 | `POST .../challenge`（若需刷新质疑）、`POST .../ack-review` | 展示 M5b 结果卡片 |
| `task_revise` | 推进一步 | `advance` | Spec 修订后进入搜索 |
| `searching` / `optimizing` | **运行内层搜索**（一轮 = 一次 `run_inner_loop_step`） | `POST .../run-search` | 每点一次产生新一批 `experiment_id`；UI 应用 **「轮」** 概念聚合 |

**「多轮搜索」前端模型（对齐后端）**

- **定义**：用户每成功调用一次 `run-search`，记为 **第 N 轮**（本地或后端可增加 `search_round` 字段；若暂无，则用时间桶：`run-search` 调用时间 + 返回的 `experiment_ids[]` 作为一轮）。  
- **展示**：  
  - **时间轴**：每轮一个节点，展开为该轮 `experiment_id` 列表及状态。  
  - **表格**：全局仍按 `created_at` 排序；增加列「所属轮次」（由前端根据「相邻两次 run-search 之间的实验」推断，或后续后端写入 `params_json.round`）。  
- **图表**（与 M10 一致，不臆造指标）：  
  - **预算消耗**：`budget_used / budget_total`（已有 progress）。  
  - **primary_score 趋势**：按 `created_at` 排序的成功实验折线图（数据源 `training_runs` 或 `GET .../experiments`）。  
  - **按状态堆叠**：`progress.experiments.by_status` 柱状或条带。  
  - **每轮对比**（P1）：同一轮内多条 `experiment_id` 的 `primary_score` 柱状图。  

图表库选型不限（Canvas / ECharts / 轻量 SVG），须响应式宽度 **不超过执行面板同列 `max-width`**。

---

### 4.4 实验 Review（任务审查环）

**触发**（后端已定义）：基线后进入 `task_review`、或内层停滞/失败率触发。

| 交互 | API | UI |
|------|-----|-----|
| 拉取质疑报告 | `POST .../challenge`（幂等需谨慎：后端在 `TASK_REVIEW` 内可能多次） | 卡片列表：`severity` 色条、`description`、`suggestion` |
| 用户确认继续搜索 | `POST .../ack-review` | 主按钮 + 二次确认；成功后刷新 `state` |
| 自动修复路径 | 后端 `apply_auto_fix` 已存在 | 展示「已自动修订 Spec」toast + Spec diff（若有接口） |

---

### 4.5 实验总结（终态）

**触发**：`workflow_state === completed`（或 `paused`）。

| 内容 | 数据源 |
|------|--------|
| 最终最优 | `progress.search.best_primary_score`、`best_experiment_id` |
| 模型产物 | M9 / `model_bundle` 路径（artifacts 内） |
| 一句话总结 | P1：可由 LLM 基于 M10 汇总生成；**P0** 用规则模板：「共 N 次实验，最优 score，终态 completed」 |
| 导出 | P1：`activity.log` + 关键 yaml 打包下载 |

此区放在执行面板**下方**或独立 Tab「总结」，仍遵守居中 `max-width`。

---

### 4.6 LLM 关键思考过程

| 交互 | 数据源 |
|------|--------|
| 时间线 | `GET /api/sessions/{id}` 内 `llm_traces` 或 `GET .../llm-traces` |
| 每条展示 | `ts`、`module`、`label`、`prompt_summary`、`response_preview` |
| 展开全文 | P1：`messages` 完整 JSON（注意脱敏）；P0 仅摘要 |
| 与状态机关联 | 在状态机节点上显示「该阶段最近一次 `module`」 |

**导航**：侧栏「思考链」可默认 **重定向到** `#/history/{last_session_id}?tab=llm`** 或独立 `#/reasoning?session=`**，但必须带 `session_id` 以保持隔离。

---

## 5. API 映射清单（实现验收用）

| UI 能力 | Method + Path | 备注 |
|---------|---------------|------|
| 创建会话 | `POST /api/sessions` 等 | 已有 |
| 会话详情 | `GET /api/sessions/{id}` | 含 `progress`、`training_runs`、`activity_log`、`llm_traces`、`ui_state` |
| 删除会话 | `DELETE /api/sessions/{id}` | 已有 |
| 会话日志 | `GET /api/sessions/{id}/logs` | 已有 |
| 训练日志增量 | `GET .../runs/{eid}/logs?offset=` | 已有 |
| 训练进度 | `GET .../runs/{eid}/progress` | 已有 |
| 推进 / 搜索 | `POST /api/projects/{id}/advance`、`.../run-search` | `project_id === session_id` |
| 质疑 / 确认 | `POST .../challenge`、`.../ack-review` | 已有 |
| 聚合进度 | `GET /api/projects/{id}/progress` | 可与详情合并减少请求 |
| Manifest / Directive | **待实现** `GET .../manifest`、`GET .../directives/latest` | 列入 P1，避免前端伪造 |

---

## 6. 分阶段交付（建议）

| 阶段 | 内容 |
|------|------|
| **P0** | 布局居中规范；详情页状态机 + 执行面板 + 增量日志 + 按钮锁；列表一句话状态；Review/ack 基础 UI；`llm_traces` 只读列表 |
| **P1** | 多轮搜索时间轴 + score 折线 + 按轮聚合；总结模板与导出；Manifest/Directive API 对接；LLM 全文展开与脱敏 |
| **P2** | 多实验对比、DSL diff、与 M9 部署联动 |

---

## 7. 与《前端页面规划》的关系

- `FRONTEND_UI_PLAN.md` 保留为**愿景与模块全景**。  
- **本文档**为交付与验收的**交互 + 布局 + 状态机 + API** 单一事实来源（SSOT）；后续迭代以本文为准修订。

---

## 8. 修订记录

| 日期 | 说明 |
|------|------|
| 2026-05-26 | 初版：对齐当前会话 API、M11 状态、M10/M8 日志流、执行区居中布局、多轮搜索与图表需求 |
