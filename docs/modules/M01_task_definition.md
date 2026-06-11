# M1 任务定义与项目管理

## 职责

将业务语言与原始数据转化为持久化 **Task Spec**，并支撑 Web 项目管理。

## 子模块

### M1a 业务对话引导器

| 项 | 说明 |
|----|------|
| 类型 | LLM 对话服务 |
| 输入 | `conversation_history: list[{role, content}]` |
| 系统提示 | 引导业务目标、误判代价、场景、上线约束、禁用字段 |
| 输出 | `business_intent.json`（Business Intent Profile） |

**Business Intent Profile 字段**：

- `business_goal: str`
- `cost_matrix: dict` — `false_positive` / `false_negative` 含 `description`, `cost`
- `deployment: str`
- `constraints: list[str]`

### M1b 数据静默探针

| 项 | 说明 |
|----|------|
| 类型 | Python + Pandas（无 LLM） |
| 输入 | CSV/Excel 路径 |
| 处理 | shape/dtypes/nunique/describe；缺失率；目标列推断（列名正则、类型、唯一值比例）；泄露风险（高相关、ID、时间）；类别不平衡 |
| 输出 | `data_diagnostic.json` |

### M1c 建模目标推理器

| 项 | 说明 |
|----|------|
| 类型 | LLM CoT |
| 输入 | M1a + M1b |
| 输出 | `task_spec.yaml`（见 schemas/task_spec.schema.md） |

**必须推导字段**（非用户手填）：

- `task_type`, `target_column`, `positive_label`
- `primary_metric`, `cost_function_definition`（验证集评估，Python 表达式字符串）
- `training_loss`（声明式训练损失：`kind` + `pos_weight`/`class_weight`/`focal_gamma` 等，见 task_spec.schema.md）
- `train_test_split_strategy`, `evaluation_protocol`
- `constraints`（资源、延迟、可解释性）

## 前端 UI（M1 范围）

| 页面 | 功能 |
|------|------|
| 项目向导 | 对话式 M1a |
| 数据上传 | 触发 M1b |
| Task Spec 面板 | 展示/编辑 YAML |
| 实验仪表盘 | 读 M10（与 M11 协作） |
| 部署入口 | 调 M9 |

## 持久化

```text
data_lake/projects/{project_id}/
  business_intent.json
  data_diagnostic.json
  task_spec.yaml
  task_spec_versions/
    v001.yaml
  uploads/
    raw.csv
```

## 接口

- `create_project(conversation_history, dataset_path) -> project_id` — 仅落数据
- `bootstrap_project_data(project_id)` — M1b 探针 → `awaiting_intent`
- `POST /api/sessions/{id}/intent/analyze` — 用户三项必选 + LLM 分析 → `intent_draft.json`
- `PUT /api/sessions/{id}/intent` — 确认 → `business_intent.json`
- `POST /api/sessions/{id}/task-spec/generate` — M1c → `task_spec.yaml` → `task_define`
- `generate_task_spec(project_id) -> dict` — 须 `intent_completed`
- `revise_task_spec(project_id, delta, source="m1c"|"user") -> dict` — 供 M5b 自动修正

**用户必选（Web 工作区）**：`model_paradigm`（判别式/生成式）、`task_family`（分类/回归）、`business_goal_text`。

## 测试要点

- M1b：合成 CSV（泄露列、不平衡、缺失）
- M1c：Mock LLM 返回固定 JSON → 校验 YAML schema
- 版本：连续 revise 产生 v002、v003

## 依赖

- M10：写入项目元数据（可选 `projects.parquet` 索引）
- LLM client（M1a/M1c）
