# M2 问题理解与元分析

## 职责

扮演数据科学家，基于 Task Spec 与数据样本生成 **Initial Search Manifest**，指导首次搜索与基线。

## 输入

- `task_spec.yaml`
- 数据集前 5 行（+ 列统计摘要，可复用 M1b）
- 字段描述（来自 diagnostic）

## 处理（单次 LLM）

提示词要求输出：

1. 任务本质（树模型 vs 深度学习偏好及理由）
2. 建议基线列表（≥2：一个 ML、一个 NN）
3. 搜索空间初步建议（层数、学习率等范围）
4. **Tabular NN 输入维度决策**（ADR-009）：由本模块 LLM 根据 Task Spec、M1b 诊断、样本行推理特征空间，写入 `nn_input_schema`，并在 NN 基线 DSL **入口 `Linear` 节点**填入具体 `in_features`（禁止留 `auto` 占位符到 M4）
5. 每个 NN 基线的初始 DSL 草稿（已含正确 `in_features`）

### nn_input_schema（LLM 产出，必填）

| 字段 | 说明 |
|------|------|
| `input_dim` | int，送入 NN 的特征维度 |
| `feature_columns` | list[str]，纳入建模的列（可与 Task Spec 一致或 LLM 建议子集） |
| `encoding_notes` | str，类别列/高基数列如何处理 |
| `input_dim_rationale` | str，推理依据（审计用） |

**推理输入**：`task_spec`（含 `forbidden_features`）、`data_diagnostic`（列类型、nunique、leakage_risks）、前 5 行样本。

**下游契约**：M3 生成/变异 NN 时以 manifest 的 `nn_input_schema` 为约束；M4 不推断维度。

## 输出：`initial_search_manifest.yaml`

```yaml
task_summary: "二分类，高度不平衡，建议代价敏感训练"
modeling_bias: tree_friendly | nn_friendly | hybrid

nn_input_schema:
  input_dim: 27
  feature_columns: ["age", "tenure", "..."]
  encoding_notes: "category_city 目标编码后并入数值特征"
  input_dim_rationale: "30 列减 target 与 2 个禁用列，city 编码不扩维"

baselines:
  - name: xgboost_baseline
    type: ml                    # ADR-010：不经 M3/M4，由 M8 独立 runner 执行
    runner: train_xgboost       # 映射 src/runners/train_xgboost.py
    config:
      max_depth: [3, 10]
      learning_rate: [0.01, 0.3]
  - name: simple_mlp
    type: nn                    # M3 → M4 → code_bundle → M8 train.py
    dsl: { ... ArchitectureDSL ... }

search_space_suggestions:
  num_layers_range: [2, 8]
  learning_rate_range: [1.0e-4, 1.0e-2]
  hidden_dim_range: [64, 512]

risks:
  - "目标不平衡 3.7%，需 class_weight 或采样"
```

## 接口

`analyze_problem(task_spec, data_sample) -> dict`

## 与工作流

- M11 在 `BASELINING` 前调用一次
- Manifest 写入 `data_lake/projects/{id}/initial_search_manifest.yaml`

## 测试要点

- 输出 YAML 可被 M6/M3 解析
- `baselines` 至少 2 项且 `type` 合法
- `nn_input_schema.input_dim` 与 NN 基线 DSL 首层 `Linear.in_features` 一致
- Mock LLM：给定固定 diagnostic → 维度与 rationale 非空

## ML 与 NN 路径（ADR-010）

| type | 下游 |
|------|------|
| `ml` | M7 `runner_type=ml` → M8 `src/runners/{runner}.py`；无 `dsl_yaml` |
| `nn` | M3 → M4 → M7 `runner_type=nn` → M8 bundle `train.py` |

M2 **不为** `type: ml` 生成 Architecture DSL。

## 依赖

- M1 task_spec
- M3 DSL schema（仅 NN 基线提示词内嵌）
