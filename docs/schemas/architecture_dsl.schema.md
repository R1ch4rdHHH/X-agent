# Architecture DSL Schema

## 输入维度（ADR-009）

- Tabular 场景下，**入口节点**（入度为 0 的 `Linear`）的 `in_features` 由 **M2 元分析 LLM** 在 `initial_search_manifest.yaml` 中决策并写入基线 DSL。
- M3 后续架构须与 manifest 中的 `nn_input_schema.input_dim` 对齐。
- M4 编译期**不**解析数据集、**不**替换 `auto` 占位符；维度缺失或不一致应在 M2/M3 或 dry_run 阶段失败。

## YAML 示例（简单 MLP）

```yaml
name: simple_mlp_v1
nodes:
  - id: input
    params:
      type: Linear
      params: { in_features: 32, out_features: 128 }
  - id: bn1
    params:
      type: BatchNorm1d
      params: { num_features: 128 }
  - id: relu1
    params:
      type: ReLU
      params: {}
  - id: hidden
    params:
      type: Linear
      params: { in_features: 128, out_features: 64 }
  - id: relu2
    params:
      type: ReLU
      params: {}
  - id: output
    params:
      type: Linear
      params: { in_features: 64, out_features: 1 }

edges:
  - [input, bn1]
  - [bn1, relu1]
  - [relu1, hidden]
  - [hidden, relu2]
  - [relu2, output]

skip_connections: []

submodules: {}
```

## 带跳跃连接示例

```yaml
skip_connections:
  - [input, hidden]  # 需 M4 处理维度 match（如投影层）
```

## 节点 type 白名单（首期）

| type | 适用 |
|------|------|
| Linear, BatchNorm1d, ReLU, Dropout, Flatten | Tabular / MLP |
| Conv2d, BatchNorm2d, AdaptiveAvgPool2d, MaxPool2d | 图像 |
| Embedding | 高基数类别（后期） |

扩展流程：更新 NODE_MAP + M3 提示词 + 本表。

## 校验规则

1. 所有 `edges` / `skip_connections` 引用的 id 存在于 `nodes`
2. 图无环（DAG）
3. 入度为 0 的节点唯一（数据入口）
4. 出度为 0 的节点唯一或与 loss 连接（输出头）
5. `name` 项目内建议唯一

## 与 SearchDirective 的关系

- `must_include`：至少一个 node.params.type 在列表中
- `max_params`：M4 dry_run 估算参数量回传 M3（可选迭代）

## Pydantic 模型

见 [M03_architecture_design.md](../modules/M03_architecture_design.md)。
