# 分组开发与阶段计划

## 组 A：基础数据流（M1 + M10）

**目标**：用户上传数据 → 生成并持久化 Task Spec。

| 任务 | 模块 | 优先级 |
|------|------|--------|
| A1 | M10 目录初始化 + ExperimentStore/InsightStore 骨架 | P0 |
| A2 | M1b 探针（无 LLM） | P0 |
| A3 | M1a/M1c LLM 抽象 + Mock 实现 | P0 |
| A4 | `create_project` + `generate_task_spec` 集成 | P0 |
| A5 | 单元测试：探针、schema 校验 | P1 |

**集成检查点 CP-A**：`data_lake/projects/{id}/task_spec.yaml` 可被下游读取。

**预估**：3～5 人日（含测试）

---

## 组 B：核心搜索（M2 / M3 / M4 / M5a / M6）

**目标**：在无真实 GPU 下跑通内层逻辑链。

| 任务 | 模块 | 优先级 |
|------|------|--------|
| B1 | DSL Pydantic + schema 文档对齐 | P0 |
| B2 | M2 manifest 生成 | P0 |
| B3 | M3 directive → DSL 列表 | P0 |
| B4 | M4 Jinja2 + py_compile + dry_run | P0 |
| B5 | M6a/b/c/d + Optuna 本地 study | P0 |
| B6 | M5a 洞察 + embedding + InsightStore FAISS（ADR-011，MVP 必需） | P0 |
| B7 | Mock M8 固定 metrics 闭环（nn + ml 两 runner） | P0 |
| B8 | ML 基线 `train_xgboost` runner 桩（ADR-010） | P0 |

**集成检查点 CP-B**：单次 `get_next_directive` → M3 → M4 → 写入 M10（mock 执行）→ M6 下一轮；且 M6c 可经 FAISS 召回 ≥1 条相关 insight。

**依赖**：CP-A

**预估**：8～12 人日

---

## 组 C：执行与部署（M7 / M8 / M9）

**目标**：真实单卡训练一次并注册模型。

| 任务 | 模块 | 优先级 |
|------|------|--------|
| C1 | M8 Conda 沙箱 + 超时/OOM | P0 |
| C2 | M7 队列 + GPU 检测 | P0 |
| C3 | M10 append 与 artifact 路径对齐 | P0 |
| C4 | M9 register + promote 桩 | P1 |
| C5 | 端到端实验测试（小数据集） | P0 |
| C6 | model_bundle + requirements.txt + environment.lock（ADR-012） | P0 |

**集成检查点 CP-C**：真实 `experiment_id` succeeded 行出现在 Parquet。

**依赖**：CP-B（M4 bundle 可用）

**预估**：5～8 人日

---

## 组 D：横切与 UI（M11 / M12 / 前端）

**目标**：可操作的 Web 仪表盘与自动编排。

| 任务 | 模块 | 优先级 |
|------|------|--------|
| D1 | M12 structlog + Prometheus | P1 |
| D2 | M11 状态机 + workflow tick | P0 |
| D3 | FastAPI 路由（INTERFACE 草案） | P0 |
| D4 | SPA：项目向导、Spec、实验列表 | P1 |
| D5 | M12 AST 接入 M4 | P0 |

**集成检查点 CP-D**：Web 创建项目 → M11 驱动至 SEARCHING → 列表见实验。

**依赖**：CP-A；可与 CP-C 并行（M11 先用 Mock M8）

**预估**：8～10 人日

---

## 组 E：外层循环（M5b + M11 扩展）

**目标**：任务定义质疑与自动修正。

| 任务 | 模块 | 优先级 |
|------|------|--------|
| E1 | M5b challenge_task | P0 |
| E2 | M11 TASK_REVIEW / TASK_REVISE 转移 | P0 |
| E3 | M1c revise + spec 版本 | P0 |
| E4 | 前端质疑报告展示 | P1 |

**集成检查点 CP-E**：人为构造高假阳性实验 → M5b 报告 → 用户或自动修订 → 新搜索轮次。

**依赖**：CP-C、CP-D

**预估**：4～6 人日

---

## 并行矩阵

```text
时间轴 →
Week 1-2:  [A────────]
Week 2-4:       [B────────────]
Week 3-5:            [C──────]
Week 3-5:            [D──────]  (M11 mock)
Week 5-6:                 [E───]
```

| 组 | 可并行 | 阻塞 |
|----|--------|------|
| A | — | — |
| B | A | A |
| C | B（M4） | B 部分 |
| D | A | M11 需 B 接口稳定后联调 |
| E | C+D | C+D |

## 最小垂直切片（推荐首条端到端）

1. 组 A：小 CSV + Mock LLM → task_spec  
2. 组 B：仅 `simple_mlp` 基线 + Mock M8  
3. 组 C：一条真实训练  
4. 组 D：单页实验列表  

外层环（E）可第二批上线。
