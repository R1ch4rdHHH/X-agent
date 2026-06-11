# Task Spec Schema

**文件**：`data_lake/projects/{project_id}/task_spec.yaml`

## 完整示例

```yaml
version: 1
project_id: proj_abc123

task_type: binary_classification  # binary_classification | multiclass | regression

data:
  dataset_path: uploads/raw.csv
  target_column: churn
  positive_label: 1
  feature_columns: null  # null = 除 target 外全部（扣除 constraints 禁止列）

primary_metric: custom_cost  # 或 auc, f1, mse, ...

# 训练损失（声明式，M1c LLM 生成；M4 train.py 映射为 PyTorch）
training_loss:
  kind: cross_entropy       # binary: bce|focal；multiclass: cross_entropy|focal；regression: mse
  pos_weight: auto            # 仅 binary；bce/focal；auto = fn_cost/fp_cost
  class_weight: auto          # 仅 multiclass；auto = 逆频率 × cost 比例
  label_smoothing: 0.0
  focal_gamma: 2.0            # kind=focal 时

cost_function_definition: |
  # 可用变量: y_true, y_pred, y_prob, cost_matrix
  fp_cost = 5
  fn_cost = 2000
  fp = ((y_true == 0) & (y_pred == 1)).sum()
  fn = ((y_true == 1) & (y_pred == 0)).sum()
  fp * fp_cost + fn * fn_cost

train_test_split_strategy: random  # random | time_series
evaluation_protocol: holdout       # holdout | cross_validation
test_size: 0.2
random_seed: 42

# time_series 时必填
time_column: null

constraints:
  max_training_minutes: 60
  max_model_params: 5000000
  forbidden_features:
    - user_phone
  max_false_positive_rate: null
  explainability: medium

resources:
  gpu_required: true
  batch_size_suggestion: 256

business_ref:
  business_goal: "提前识别可能流失的高价值客户"
  cost_matrix_ref: business_intent.json

created_at: "2025-05-22T10:00:00Z"
source: m1c  # m1c | user | m5b_auto
```

## 字段约束

| 字段 | 必填 | 校验 |
|------|------|------|
| task_type | ✅ | 枚举 |
| target_column | ✅ | 存在于数据集 |
| cost_function_definition | ✅ if primary_metric=custom_cost | 非空字符串 |
| train_test_split_strategy | ✅ | time_series 需 time_column |
| constraints | ✅ | 块必填；至少含 `forbidden_features`（可为 `[]`） |
| constraints.forbidden_features | | 须与 M1b leakage_risks 对齐检查 |
| cost_function_definition | 条件 | `primary_metric != custom_cost` 时可省略 |

## 版本化

修订时：

- `version` 递增
- 旧版移入 `task_spec_versions/v{NNN}.yaml`
- M10 实验记录 `task_spec_version` 字段（实现期）

## 与 M8 的契约

训练脚本读取 bundle 内 `task_spec.yaml`，在验证集上计算 `primary_metric`，stdout 打印：

```text
eval/primary: 0.75
eval/cost: 1234.5
```

M8 解析 `eval/primary` 或 `eval/cost` 写入 `primary_score`。
