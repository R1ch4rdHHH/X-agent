# SearchDirective Schema

**生产者**：M6d  
**消费者**：M3（仅 `target: nn`）、M4（`hyperparams`）、M7（间接，经 M4）

## 完整示例

```yaml
directive_id: 24
action: mutate                    # generate_initial | generate_variants | mutate
target: nn                        # 固定 nn；ml 基线不走 M3（ADR-010）

strategy: topological_mutation
mutation_focus: add_skip_connections   # M6c 语义建议；mutate 时推荐填写

base_experiment: exp_012          # generate_variants | mutate 时推荐
count: 3

constraints:
  must_include:
    - BatchNorm1d
  max_nodes: 20
  max_params: 5000000

hyperparams:                      # M6b → M4 train 模板
  learning_rate: 0.001
  batch_size: 256

rationale: "性能停滞 8 轮，提高探索"
```

## 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| directive_id | int | ✅ | 项目内单调递增 |
| action | enum | ✅ | 见下表 |
| target | enum | ✅ | MVP 固定 `nn` |
| strategy | str | | `topological_mutation` 等 |
| mutation_focus | str | | mutate 时自 M6c 填入 |
| base_experiment | str \| null | | M10 experiment_id |
| count | int | ✅ | 架构条数 |
| constraints | object | | 见 architecture_dsl.schema |
| hyperparams | object | | 训练超参，非 DSL 结构参数 |
| rationale | str | ✅ | 审计 |

## action → M3 行为

| action | base_experiment | mutation_focus | count |
|--------|-----------------|----------------|-------|
| generate_initial | null | 可选 | manifest 或 M6 指定 |
| generate_variants | 必填 | 可选 | ✅ |
| mutate | 推荐 | 推荐 | ✅ |

## 与 BASELINING 边界

- `BASELINING` **不**依赖 SearchDirective；直接消费 M2 `manifest.baselines`。
- 进入 `SEARCHING` 后 M6 才发出 directive。
