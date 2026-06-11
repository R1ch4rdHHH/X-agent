# 声明式 `feature_pipeline` 规划（方案 A）

**状态**：已确认决策 · 实现中  
**对齐**：与 `training_loss`、`cost_function_definition` 同一套「M1c 声明 → 共享模块执行 → NN/ML 共用」模式。

---

## 0. 已确认决策（2026-05-26）

| # | 议题 | 决定 |
|---|------|------|
| 1 | 分箱输出 | **A**：序数 **替换**原列（不 one-hot 展开） |
| 2 | 默认类别编码 | **A**：未配置 `feature_pipeline` 时也走默认 pipeline；**若无类别列则跳过** encode（见 7） |
| 3 | 列白名单 | **A**：保留 `data.feature_columns`；`feature_pipeline.input_columns` 可省略并继承 |
| 4 | 高基数类别 | **A**：**top-K + `__other__`** 桶 |
| 5 | 输出维度上限 | 超过 `max_output_dim`（配置默认 **512**）时 **截断**，溢出部分 **并入 `__other__`/默认桶**（优先压缩 one-hot 尾类；仍超限则裁减 `interaction` 步） |
| 6 | 交互项自动生成 | **允许**仅写 `max_pairs` 不写 `pairs`；从**数值列**两两组合，按**训练集方差乘积**降序取前 K（**不用 target**，避免泄漏） |
| 7 | 纯数值数据 | **无类别列则跳过** `encode_categorical`（no-op） |
| 8 | `input_dim` 时机 | **每次 compile / 跑基线前**再 fit 探针计算（不在生成 Task Spec 时写死） |
| 9 | 交付范围 | **一期交付四个 op**（scale、分箱、类别编码、交互），不拆 Phase 1/2 |
| 10 | 兼容 | **不兼容**旧 bundle/旧实验；旧产物视为废弃，需重跑 |

---

## 1. 目标与非目标

### 目标

- 在 `task_spec.yaml` 中增加 **`feature_pipeline`**：有序步骤列表，描述特征工程。
- M1c LLM 根据 `data_diagnostic` + 业务意图生成/修订 pipeline。
- **训练与推理一致**：仅在训练集 `fit`，验证/测试/部署 `transform`；产物可写入 `model_bundle`。
- 首期支持四类 op：**缩放**、**分箱**、**类别编码**、**交互**。
- NN（`train.py.j2`）与 ML 基线（`train_xgboost.py`）共用 `xagent.shared.feature_pipeline`。

### 非目标（首期不做）

- 任意 Python 表达式 / `exec` 自定义变换（与 `cost_function_definition` 区分开）。
- 自动特征选择（RFE、SHAP 筛特征）——可二期 `select_k_best`。
- 文本/图像 embedding、时序窗口——超出表格 MVP。
- 在 DSL/网络结构里动态改 `input_dim`（由 pipeline 输出维度驱动 manifest 即可）。

---

## 2. 现状与缺口

| 环节 | 今天的行为 | 缺口 |
|------|------------|------|
| `_load_xy` | 数值列 + `fillna(0)` + 可选 `forbidden_features` | 忽略类别列；无分箱/交互 |
| `train.py.j2` | 硬编码 `StandardScaler` | 与 spec 脱节 |
| M1c | 不生成 `feature_pipeline` | LLM 建议无法落盘 |
| M2 manifest | `input_dim` = 数值列计数 | pipeline 后维度变化需重算 |
| `model_bundle` | 存 `scaler_mean/scale` | 需泛化为 `feature_pipeline.joblib` 或 `pipeline.json` + sklearn `Pipeline` |

---

## 3. Task Spec 字段设计

```yaml
feature_pipeline:
  version: 1
  # 可选：仅使用这些列作为 pipeline 输入；null = 除 target / forbidden 外全部列
  input_columns: null
  steps:
    - op: encode_categorical
      columns: auto              # auto | [col, ...]
      method: one_hot            # one_hot | ordinal
      handle_unknown: ignore     # ignore | error
      max_categories: 32         # 防止高基数爆炸

    - op: binning
      columns: [age, tenure]
      strategy: quantile         # quantile | uniform | fixed
      n_bins: 5
      # strategy=fixed 时:
      # edges: { age: [0, 18, 35, 55, 120] }

    - op: interaction
      pairs: [[age, tenure], [sepal_length, sepal_width]]
      # 或自动生成: max_pairs: 10, only_numeric: true

    - op: scale
      columns: auto              # auto = 当前所有数值列
      method: standard           # standard | minmax | robust | none
```

### 与现有字段关系

- `constraints.forbidden_features`：**最先应用**（列永不进入 pipeline）。
- `data.feature_columns`：若为非空，作为 pipeline 的列白名单；否则 `input_columns: null` 表示「target 与 forbidden 之外的全部列」。
- **执行顺序**：先 `drop/forbidden` → 按 `steps` 顺序执行 → 输出矩阵 `X` 送入模型。

### 默认 pipeline（未配置时）

```yaml
feature_pipeline:
  version: 1
  input_columns: null
  steps:
    - op: encode_categorical
      columns: auto
      method: one_hot
      max_categories: 32
    - op: scale
      columns: auto
      method: standard
```

等价于今天「数值列 + StandardScaler」，但补上类别列 one-hot。

---

## 4. Op 语义（声明式契约）

### 4.1 `encode_categorical`

| 参数 | 说明 |
|------|------|
| `columns` | `auto`：非数值且非 target/forbidden 的列 |
| `method` | `one_hot`（默认）：`sklearn.preprocessing.OneHotEncoder`；`ordinal`：有序整数编码 |
| `max_categories` | 超过则训练期报错或合并为 `__other__`（建议：fit 时 top-K + other） |
| `handle_unknown` | 验证集未见类别 → 全零或 `__other__` 桶 |

**输出**：稀疏/稠密矩阵；`get_feature_names_out()` 供 manifest 列名追踪。

### 4.2 `binning`

| 参数 | 说明 |
|------|------|
| `strategy` | `quantile` / `uniform` / `fixed` |
| `n_bins` | quantile/uniform 分箱数 |
| `edges` | `fixed` 时 per-column 边界列表 |
| `columns` | 仅数值列；分箱后仍为数值（ordinal bin index 或 one-hot，**首期建议 ordinal 单列替换原列** 以控制维度） |

**实现**：`pd.cut` / `KBinsDissector`（sklearn）；`fit` 只在训练集算分位点。

### 4.3 `interaction`

| 参数 | 说明 |
|------|------|
| `pairs` | 显式 `[[a,b], ...]`，仅积/交叉：\(a \times b\)（首期） |
| `max_pairs` | LLM 未给 pairs 时，从数值列两两组合取前 K（按方差或相关排序） |
| `only_numeric` | 默认 true |

**输出**：新列名 `age_x_tenure`；原列保留（可二期加 `drop_original: true`）。

### 4.4 `scale`

| 参数 | 说明 |
|------|------|
| `method` | `standard` / `minmax` / `robust` / `none` |
| `columns` | `auto`：当前所有数值 dtype 列 |

**注意**：放在 pipeline **靠后**（编码/分箱/交互之后），避免对未编码类别做缩放。

---

## 5. 推荐默认步骤顺序

```text
encode_categorical → binning → interaction → scale
```

| 顺序 | 原因 |
|------|------|
| 编码在前 | 交互/分箱需要数值或可枚举表示 |
| 分箱在交互前 | 减少连续变量极端值对积的影响 |
| 交互在缩放前 | 积的特征量纲不同，仍由最后 scale 统一 |
| 缩放最后 | 与当前 `StandardScaler` 位置一致 |

M1c system prompt 应写明：**不要随意打乱顺序**；若仅缩放可省略 encode/bin/interaction。

---

## 6. 模块划分

```text
src/xagent/shared/feature_pipeline/
  __init__.py          # build_pipeline(spec) -> sklearn.pipeline.Pipeline | ColumnTransformer
  schema.py            # normalize_feature_pipeline(spec, diagnostic) -> dict
  ops.py               # 各 op 的 Step 工厂
  fit_transform.py     # fit_transform_train_val(X_train, X_val, pipeline)
  persist.py           # save/load joblib，写入 model_bundle
```

### 核心 API（拟）

```python
def normalize_feature_pipeline(
    spec: dict,
    diagnostic: dict | None = None,
    *,
    raw: Any = None,
) -> dict: ...

def build_sklearn_pipeline(
    pipeline_spec: dict,
    *,
    forbidden: set[str],
    target: str,
) -> Pipeline: ...

def apply_pipeline(
    df: pd.DataFrame,
    pipeline: Pipeline,
    *,
    fit: bool = False,
) -> tuple[np.ndarray, list[str]]: ...
# fit=True 仅在训练折；返回 (X, feature_names)
```

### 训练脚本接入

1. `_load_xy` 改为 `_load_frame` → `DataFrame`（保留列名）。
2. `train_test_split` 在 **行** 上划分，再对 `X_train` fit pipeline，`X_test` transform。
3. 删除 `train.py.j2` 内硬编码 `StandardScaler`。
4. `train_xgboost.py` 同样调用 `apply_pipeline`。
5. 保存：`joblib.dump(pipeline, model_bundle/feature_pipeline.joblib)`；`manifest.json` 增加 `feature_names`、`input_dim`。

### 编译期 dry_run

- `compile_and_validate` 可选：用项目 CSV 前 100 行跑 `fit_transform` 冒烟，检查 `input_dim` 与 DSL `in_features` 一致（不一致则 CompileError 或警告写 manifest）。

---

## 7. M1c LLM 集成

### Prompt 增补

- `required_fields` 增加 `feature_pipeline`。
- 提供 `diagnostic_summary`：`column_stats`（dtype、nunique、缺失率）、`high_cardinality_cols`。
- 约束示例：
  - 小样本（`row_count < 500`）：避免过多 `interaction` / 高 `max_categories`。
  - 泄露列必须在 `forbidden_features`，不得出现在 pipeline `columns`。
  - 高基数类别：`ordinal` 或提高 `max_categories` 上限前合并。

### 规范化 `normalize_feature_pipeline`

- 非法 `op` → 丢弃或回退默认 pipeline。
- `columns: auto` 解析为实际列名列表（写入 spec 可选，或运行时再解析）。
- LLM 返回 `pairs: "age,tenure"` 等松散格式 → 规整为 `[[age, tenure]]`。

### 与 M2 manifest

- `generate_initial_manifest` / `ensure_manifest`：在 task_spec 存在 `feature_pipeline` 时，用 **探针 fit**（或读上次实验 pipeline 元数据）更新 `nn_input_schema.input_dim`。
- 首期可在 **生成 spec 后** 同步跑一次 `fit` on full train split 写 `data_lake/.../feature_schema.json`（列名 + dim）。

---

## 8. 安全与稳定性

| 风险 | 对策 |
|------|------|
| 维度爆炸（one-hot × interaction） | `max_categories`、限制 `max_pairs`、`n_bins` 上限（配置 `feature_pipeline.max_output_dim`） |
| 验证集未知类别 | `handle_unknown=ignore` |
| 分箱边界泄漏 | 仅在 train fit `KBinsDiscretizer` |
| 非可序列化对象 | 统一 joblib；NN `model.pt` 仅存 `state_dict`，pipeline 单独文件 |
| 与 `forbidden_features` 冲突 | normalize 阶段剔除 |

---

## 9. 分阶段交付

### 一期（当前迭代，四 op 齐）

- [ ] `shared/feature_pipeline/`：`normalize` + encode / binning / interaction / scale
- [ ] 接入 `train.py.j2` / `train_xgboost.py`；移除硬编码 `StandardScaler`
- [ ] M1c prompt + `normalize_feature_pipeline`
- [ ] compile / 基线前 `probe_feature_dim` 更新 manifest `input_dim`
- [ ] `feature_pipeline.joblib` 进 `model_bundle`
- [ ] 单测 + `task_spec.schema.md`

### 二期 — 体验（可选）

- [ ] Web「配置」Tab 展示/编辑 `feature_pipeline` YAML
- [ ] M5b `revise_task_spec` 可改 pipeline 并触发 baseline 重跑
- [ ] M2 `initial_search_manifest.preprocessing` 与 spec pipeline 对齐（避免两套说法）

---

## 10. 示例（Iris 多分类）

业务：禁用 `petal_*`，用萼片 + 交互，类别列无。

```yaml
feature_pipeline:
  version: 1
  input_columns: [sepal_length, sepal_width]
  steps:
    - op: interaction
      pairs: [[sepal_length, sepal_width]]
    - op: scale
      columns: auto
      method: standard
```

若未来数据含 `origin` 字符串列：

```yaml
steps:
  - op: encode_categorical
    columns: [origin]
    method: one_hot
    max_categories: 16
  - op: binning
    columns: [sepal_length]
    strategy: quantile
    n_bins: 4
  - op: scale
    columns: auto
    method: standard
```

---

## 11. 测试清单

| 用例 | 断言 |
|------|------|
| 仅 `scale/standard` | 与现网 StandardScaler 数值接近 |
| one-hot 后 `input_dim` | manifest / DSL `in_features` 一致 |
| `binning` quantile | train/test 同分布无泄漏（test 仅用 train 边界） |
| `interaction` pairs | 新列存在且可训练 |
| 非法 op / 超 `max_output_dim` | normalize 回退或 CompileError |
| 空 pipeline | 等价仅数值列 + fillna |

---

## 12. ~~开放问题~~（已关闭，见 §0）

---

## 13. 相关文件（实现时改动）

| 文件 | 改动 |
|------|------|
| `m1_task/task_spec.py` | LLM 字段 + `normalize_feature_pipeline` |
| `shared/feature_pipeline/*` | 新建 |
| `m4_codegen/templates/train.py.j2` | 使用 pipeline |
| `runners/train_xgboost.py` | 同上 |
| `m2_meta/manifest.py` | `input_dim` 来源 |
| `m8_sandbox/model_bundle` | 持久化 pipeline |
| `docs/schemas/task_spec.schema.md` | 文档 |

---

**下一步**：按 §0 决策实现；旧项目重跑基线/搜索以生成新 `feature_pipeline.joblib`。
