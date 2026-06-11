# 总体规划（Plan First）

## 1. 规划目标

在编码前冻结以下交付物，避免实现阶段口径漂移：

- 系统边界与约束（单机单卡、Parquet、无 DB）
- 12 模块职责与输入输出契约
- 双层循环的触发条件与状态机
- 分组开发顺序与集成检查点
- Schema 与存储布局

**本阶段产出**：`docs/` 下 Markdown 规格；**禁止**：业务逻辑代码、依赖安装脚本（除本文档提及的占位说明）。

## 2. 成功标准（MVP）

| 能力 | 验收标准 |
|------|----------|
| 任务定义 | 用户对话 + 上传 CSV → 生成 `task_spec.yaml` 并版本化 |
| 元分析 | 产出 `initial_search_manifest.yaml`，含至少 2 条基线 |
| 内层搜索 | 完成 ≥1 轮：M6 指令 → M3 DSL → M4 代码包 → M7 入队 → M8 训练 → M10 落盘 |
| 搜索决策 | M6b/M6c/M6d 三通道合并为 `SearchDirective`，可追溯 `rationale` |
| 反思 | 每 5 次实验 M5a 写入 `insights.parquet`（含 embedding） |
| 洞察检索 | M6c 经 FAISS `search_similar_insights` 召回 top-k 相关经验（ADR-011） |
| 外层检查 | 基线完成或停滞 10 轮触发 M5b，产出 `TaskChallengeReport` |
| 工作流 | M11 驱动项目状态 `INIT` → … → `SEARCHING`，可人工暂停 |
| 可观测 | M12 暴露队列长度、GPU 占用、实验延迟指标 |
| 模型交付 | 每次实验及 loop 终点 `model_bundle/` 含 **requirements.txt** + 环境锁（ADR-012） |
| 环境独立 | 仅使用 X-agent 自维护沙箱，不依赖仓库外项目 |

**非 MVP（后续迭代）**：跨项目/global FAISS、Docker 强隔离、多项目并发、MinIO。

## 3. 里程碑

### M0：规划冻结（当前）

- [x] 文档集建立
- [x] 技术评审（接口、Schema、状态机）— 见 [development/M0_REVIEW.md](development/M0_REVIEW.md)
- [ ] 确定 LLM Provider 与密钥注入方式（config 草案已有；实现前配置 env，组 A 可用 Mock）

### M1：数据地基（组 A）

- M10 `ExperimentStore` / `InsightStore` 读写 API
- M1b 静默探针（纯 Pandas，无 LLM）
- M1a/M1c 对话与 Task Spec 生成（可 Mock LLM）
- 交付：`project/{id}/task_spec.yaml` + 探针 JSON

### M2：搜索环骨架（组 B，Mock 执行）

- M2 元分析 → Manifest
- M3 DSL Pydantic 模型 + LLM 生成桩
- M4 Jinja2 编译 + `py_compile` + dry_run
- M6 状态重建 + 三通道仲裁（Optuna study 本地文件）
- M5a 定时洞察（Mock 或规则模板）
- 集成：不跑真实 GPU，M8 返回固定 metrics

### M3：执行闭环（组 C）

- M7 单 worker 队列 + `nvidia-smi` 空闲检测
- M8 Conda 沙箱 subprocess + 超时/OOM 分类
- M9 注册与 FastAPI 推理桩
- 集成：端到端 1 次真实实验写入 Parquet

### M4：编排与 UI（组 D）

- M11 `transitions` 状态机 + 后台轮询
- M12 structlog + Prometheus 指标
- Web：项目向导、Spec 面板、实验列表

### M5：外层循环（组 E）

- M5b 任务质疑 + M1c 自动修正路径
- M11 扩展 `TASK_REVIEW` / `TASK_REVISE` 转移

## 4. 模块依赖图

```mermaid
flowchart TB
  subgraph UI["交互"]
    M1[M1 Task Def]
    FE[Web UI]
  end
  subgraph Agent["智能体"]
    M2[M2 Meta]
    M3[M3 Arch]
    M4[M4 Code]
    M5a[M5a Model Reflect]
    M5b[M5b Task Reflect]
    M6[M6 Search Ctrl]
  end
  subgraph Exec["执行"]
    M7[M7 Dispatch]
    M8[M8 Sandbox]
    M9[M9 Registry]
  end
  subgraph Infra["基础设施"]
    M10[M10 Lake]
    M11[M11 Workflow]
    M12[M12 Monitor]
  end

  FE --> M1
  M1 --> M2
  M2 --> M6
  M6 --> M3 --> M4 --> M7 --> M8
  M8 --> M10
  M10 --> M5a --> M6
  M8 --> M9
  M10 --> M5b
  M5b --> M1
  M11 -.-> M1 & M2 & M6 & M7 & M5a & M5b
  M12 -.-> M4 & M7 & M8
```

## 5. 关键决策记录（ADR 摘要）

| ID | 决策 | 理由 | 备选 |
|----|------|------|------|
| D1 | 架构用 YAML DSL，非直接生成 Python | 降语法错误，对齐 NADER | 直接 Code-LLM |
| D2 | M3 变异由 LLM 语义执行 | 灵活，避免过早固化算子库 | 硬编码 Insert/Delete |
| D3 | 搜索三通道仲裁 | 数值探索 + 语义 + 规则兜底 | 纯 BO 或纯 LLM |
| D4 | Parquet 分区按日 | 单机追加写简单 | SQLite |
| D5 | GPU 串行队列 | 单卡约束 | 多卡并行（后期） |
| D6 | 代价函数字符串 eval（M8 受控环境） | 业务自定义 metric | 仅固定 sklearn metric |
| D7 | Tabular NN `in_features` 由 M2 LLM 元分析决策 | 特征集与业务约束需语义推理 | M4 读表推断 / Task Spec 写死 |
| D8 | ML 基线（XGBoost）独立 M8 脚本，不经 M4 | 无 DSL，避免 M4 双模板 | 统一 M4 bundle（方案 A） |
| D9 | FAISS 洞察检索 MVP 必需 | M6c 需语义相关经验，非仅时间序 | 仅 get_insights 最近 N 条 |
| D10 | 环境独立 + 模型包强制 requirements | 可复现、无外部耦合 | 共用 causal-mmoe 环境 |

完整 ADR 见 [development/DECISIONS.md](development/DECISIONS.md)（ADR-009～012，原 OQ-1～4 均已关闭）。

## 6. 风险与缓解

| 风险 | 影响 | 缓解 |
|------|------|------|
| LLM 输出 DSL 非法 | 搜索停滞 | M4 校验 + M6c 失败恢复 |
| 自定义 cost 导致目标偏离 | 业务错误模型 | M5b 外层质疑 + 假阳性约束 |
| 训练脚本逃逸 | 安全 | M12 AST 拦截 + 沙箱无网络 |
| Parquet append 兼容性 | 写失败 | 统一 fastparquet/pyarrow 策略，日分区单文件 |
| 单卡队列堆积 | 延迟 | 优先级 + 预算耗尽提前停止 |

## 7. 规划文档清单

| 路径 | 状态 |
|------|------|
| `README.md` | ✅ |
| `docs/PLAN.md` | ✅ |
| `docs/ARCHITECTURE.md` | ✅ |
| `docs/DATA_FLOW.md` | ✅ |
| `docs/INTERFACE_CONTRACTS.md` | ✅ |
| `docs/CONFIG_AND_BOOTSTRAP.md` | ✅ |
| `docs/modules/M01–M12` | ✅ |
| `docs/development/*` | ✅ |
| `docs/schemas/*`（含 model_bundle、search_directive、node_map_mvp） | ✅ |
| `docs/development/M0_REVIEW.md` | ✅ |

## 8. 评审检查清单（M0 已完成 2025-05-22）

- [x] Task Spec 是否覆盖 `cost_function_definition` 与 `constraints` — 通过，见 M0_REVIEW §1
- [x] `SearchDirective` 是否足够驱动 M3 全部 action — 通过；已补 `mutation_focus`、`target`、[search_directive.schema.md](schemas/search_directive.schema.md)
- [x] M11 状态是否与内层/外层触发点对齐 — 通过；已补 `should_task_review` 表
- [x] Parquet 列能否重建 M6a — 有条件通过；已补 [parquet_schemas.md](schemas/parquet_schemas.md) M6a 重建节
- [x] model_bundle 强制 requirements + environment.lock — 通过（ADR-012）
- [x] M4 NODE_MAP 覆盖 tabular MLP + 简单 CNN — 通过；见 [node_map_mvp.schema.md](schemas/node_map_mvp.schema.md)

**评审报告**：[development/M0_REVIEW.md](development/M0_REVIEW.md)

---

*规划版本：v0.1 | 下一阶段：组 A 实现*
