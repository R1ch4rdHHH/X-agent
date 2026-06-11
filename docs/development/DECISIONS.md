# 架构决策记录（ADR）

## ADR-001：架构表示使用 YAML DSL

**状态**：已接受

**上下文**：LLM 直接生成 PyTorch 代码语法错误率高。

**决策**：采用 NADER 风格的图 DSL，M3 只改 YAML，M4 编译。

**后果**：需维护 NODE_MAP 与模板；DSL 校验层必备。

---

## ADR-002：搜索决策三通道仲裁

**状态**：已接受

**决策**：M6b（Optuna）+ M6c（LLM）+ M6d（规则），非单一反思。

**后果**：实现与测试复杂度上升；需记录 `rationale` 便于调试。

---

## ADR-003：元数据 Parquet 无数据库

**状态**：已接受

**决策**：`data_lake/` 分区 Parquet + 文件 YAML。

**后果**：并发写需单写者；跨日查询用 pandas concat。

---

## ADR-004：GPU 串行队列

**状态**：已接受

**决策**：M7 单消费者 + nvidia-smi 空闲检测。

**后果**：多样本并行需后期扩展多卡。

---

## ADR-005：代价函数动态定义

**状态**：已接受（有风险）

**决策**：Task Spec 存 Python 表达式，M8 受控 eval。

**后果**：必须 M5b 审查 + M12 限制 eval 范围；备选方案为预注册 metric 枚举。

---

## ADR-006：M3 变异不硬编码算子

**状态**：已接受

**决策**：LLM 语义级 Insert/Delete/Replace/Connect。

**后果**：变异一致性弱于程序算子；靠 M4 校验兜底。

---

## ADR-007：工作流 transitions 库

**状态**：提议中

**决策**：优先 `transitions`，若过重则自研枚举表。

**评审点**：M11 是否需要可视化状态图导出。

---

## ADR-008：首期队列内存 Queue

**状态**：已接受

**决策**：`queue.PriorityQueue`，Redis 为可选。

**后果**：M7 重启丢队列；实现期可选 pickle 恢复。

---

## ADR-009：Tabular NN 输入维度由 M2 元分析（LLM）决策

**状态**：已接受（原 OQ-1 已关闭）

**上下文**：表格数据 NN 第一层 `in_features` 取决于特征列集合，无法在架构搜索前写死。

**决策**：

- **负责人**：M2（问题理解与元分析）
- **时机**：生成 `initial_search_manifest.yaml` 时，由 **LLM 接口** 结合 Task Spec、M1b 诊断、数据样本做链式推理
- **产出**：Manifest 中显式字段 `nn_input_schema`（见 M02 规格），并在每个 NN 基线 `dsl` 的首层 `Linear` 写入具体 `in_features`
- **下游**：M3 变异时继承该维度或按 SearchDirective 调整；M4 **仅编译 DSL 字面量**，不做维度推断

**LLM 决策需考虑**：`target_column`、`constraints.forbidden_features`、高基数/类别列是否编码、是否多表拼接等；输出须附 `input_dim_rationale` 便于审计。

**后果**：M2 提示词与测试用例需覆盖维度推理；M3 提示词须注入 `nn_input_schema`；维度错误在 M4 dry_run 暴露后由 M6 回流重新触发 M2/M3，而非 M4 自动改数。

---

## ADR-010：ML 基线走独立 M8 脚本（方案 B，原 OQ-2 已关闭）

**状态**：已接受

**上下文**：M2 manifest 中 `type: ml` 基线（如 XGBoost）无 Architecture DSL，与 NN 的 M3→M4 PyTorch 编译路径不同。

**决策**（方案 B）：

- **不经过 M3/M4**：ML 基线不生成 `code_bundle`，`dsl_yaml` 为空
- **执行路径**：M7 任务带 `runner_type: ml` + `ml_script_path`（或 `baseline_name` 解析到仓库内固定脚本）
- **M8**：按 `runner_type` 分支——`nn` 执行 bundle 内 `train.py`；`ml` 执行独立脚本（如 `src/runners/train_xgboost.py`），同样读 Task Spec、输出统一 `metrics.json` 与 stdout 指标行
- **Manifest**：`type: ml` 基线仅含 `config` 超参 JSON，由 M8 脚本或 M7 注入 CLI/环境变量

**仓库约定（实现期）**：

```text
src/runners/
  train_xgboost.py    # 首期 ML 基线
  train_sklearn_*.py  # 可选扩展
```

**GPU**：ML 基线默认 CPU；`task_spec.resources.gpu_required=false` 时 M7 可不等待 GPU 空闲（配置项 `execution.ml_allow_cpu_while_gpu_busy`）。

**后果**：M7 `Task` 结构扩展；M11 `BASELINING` 需分别 enqueue ML 与 NN；M9 注册 ML 产物为 `model.json`/`model.pkl` 而非仅 `.pt`。

---

## ADR-011：FAISS 洞察向量检索为 MVP 必需（原 OQ-3 已关闭）

**状态**：已接受

**决策**：

- **MVP 必须**实现 `InsightStore.search_similar_insights`（FAISS），不可仅用「最近 N 条」时间序替代
- **M5a**：每条建模洞察写入时**必须**生成 `embedding`（实现期：sentence-transformers 本地模型或 LLM embedding API，由 `config.embedding` 指定）
- **M6c**：语义推理前**必须**调用 `search_similar_insights(project_id, query_embedding, top_k=3)`；`query_embedding` 由当前状态摘要（实验趋势 + 最新 directive 文本）嵌入得到
- **M10**：`append_insight` 后重建项目级 FAISS 索引；持久化 `data_lake/projects/{id}/insights/.faiss` + `id_map.json`

**依赖**：`faiss-cpu`（首期单机）；索引维度与 embedding 模型一致。

**非目标（可二期）**：跨项目全局索引、GPU 版 FAISS、百万级增量索引。

**后果**：组 B 增加 embedding 与 FAISS 集成任务；CP-B 验收须包含「相似洞察检索」单测；MVP 成功标准增加一条（见 PLAN.md）。

---

## ADR-012：运行环境完全独立 + 模型产物强制 requirements（原 OQ-4 已关闭）

**状态**：已接受

**决策**：

1. **环境独立**：X-agent **不依赖**仓库外任何项目（含 `causal-mmoe-pricing` 等）；不挂载外部 `conf/`、不共用外部 Conda env；沙箱仅使用 X-agent 自维护的 `environments/xagent-sandbox`（Conda/Docker 定义在仓库内）。
2. **版本管理**：
   - **平台**：X-agent 自身 `VERSION` / git tag（如 `0.1.0`）写入每次产物 `environment.lock.json`
   - **任务**：`task_spec.yaml` 的 `version` 字段（已有）
   - **实验**：`experiment_id` + `manifest.json` 中的 `task_spec_version`、`xagent_version`、`sandbox_env_revision`
3. **requirements 强制**：每次实验成功结束（单次 task）及每个 loop 对外输出的**最终模型包**必须包含 **`requirements.txt`（pip 固定版本，`==`）**：
   - **M8**：训练成功后在 artifact 目录执行 `pip freeze`（或等价）生成/更新 `requirements.txt`
   - **M4 bundle**：初始 `requirements.txt` 为下界；M8 以沙箱实际安装为准覆盖写入 artifact
   - **Loop 终点**（`FINAL_EVAL` / `COMPLETED` / `promote_to_production` / 内层轮次选出 best）：将 best 实验的 `model_bundle/` 复制到 `model_registry/`，**必须**含 `requirements.txt` + `environment.lock.json`（见 [schemas/model_bundle.schema.md](../schemas/model_bundle.schema.md)）

**禁止**：Task Spec `constraints` 引用仓库外路径；M8 挂载父目录其他项目代码。

**后果**：M8/M9/M11 增加 bundle _finalize 步骤；CI 校验 artifact 缺 `requirements.txt` 则失败；README 说明独立安装方式。

---

## ADR-013：内层搜索采用 Proposer–Modifier–Reflector Agent Loop

**状态**：已接受（2026-05-26）

**上下文**：借鉴 NADER / AutoResearch 的「提议→实现→训练→反思→再提议」闭环；现状 M5a 未自动执行、M3 未消费 insights，`run-search` 无明确「轮」边界。

**决策**：

1. 内层搜索标准单元为 **SearchRound**，由 `AgentLoopRunner` 串联：M6（Proposer）→ M3+M4（Modifier）→ M7+M8（Executor）→ M5a（Reflector）。
2. **Reflector 产出必须回流**：FAISS insights 进入 M6 与 M3 prompt；每轮结束执行 `reflect_on_round`（`reflect_after_each_round: true` 为默认）。
3. `POST .../run-search` 语义等价于跑一轮 Agent Loop；轮次元数据写入 `search_rounds.jsonl`。
4. 外层 M5b/M11 与 Agent Loop 正交，不替代内层反思。

**后果**：见 [`docs/AGENT_SEARCH_LOOP.md`](../AGENT_SEARCH_LOOP.md) 分期 P0–P3；M10 实验表扩展 `round_id` 为 P1。

---

## 待决问题（Open Questions）

_当前无开放 OQ；新议题请新增 OQ-N 或 ADR。_

| ID | 问题 | 负责人 | 截止日期 |
|----|------|--------|----------|
| ~~OQ-1~~ | ~~tabular NN 输入层维度~~ → **已关闭，见 ADR-009** | M2 | — |
| ~~OQ-2~~ | ~~ML 基线路径~~ → **已关闭，见 ADR-010（方案 B）** | 组 B | — |
| ~~OQ-3~~ | ~~FAISS 是否 MVP 必需~~ → **已关闭，见 ADR-011（必需）** | 组 B | — |
| ~~OQ-4~~ | ~~与外部项目共用训练环境~~ → **已关闭，见 ADR-012（独立环境 + requirements）** | 运维 | — |
