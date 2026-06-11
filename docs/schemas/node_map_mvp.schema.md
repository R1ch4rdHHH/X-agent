# NODE_MAP MVP（首期 tabular MLP + 简单 CNN）

**实现位置**：`src/m4_codegen/node_map.py`（规划期规格，M0 评审冻结）

## Tabular / MLP

| DSL `type` | PyTorch | 常用 params |
|------------|---------|-------------|
| Linear | `nn.Linear` | `in_features`, `out_features`, `bias` |
| BatchNorm1d | `nn.BatchNorm1d` | `num_features` |
| ReLU | `nn.ReLU` | — |
| LeakyReLU | `nn.LeakyReLU` | `negative_slope` |
| Dropout | `nn.Dropout` | `p` |
| Flatten | `nn.Flatten` | `start_dim`, `end_dim` |

## 简单 CNN（单输入图像）

| DSL `type` | PyTorch | 常用 params |
|------------|---------|-------------|
| Conv2d | `nn.Conv2d` | `in_channels`, `out_channels`, `kernel_size`, `stride`, `padding` |
| BatchNorm2d | `nn.BatchNorm2d` | `num_features` |
| MaxPool2d | `nn.MaxPool2d` | `kernel_size`, `stride` |
| AdaptiveAvgPool2d | `nn.AdaptiveAvgPool2d` | `output_size` |
| ReLU | `nn.ReLU` | — |
| Flatten | `nn.Flatten` | — |
| Linear | `nn.Linear` | 分类头 |

## 输出头约定

- 二分类 tabular：`out_features: 1` + `BCEWithLogitsLoss`（train 模板）
- 多分类：`out_features: num_classes`
- 回归：`out_features: 1` + MSE

## 不在 MVP NODE_MAP

| type | 计划 |
|------|------|
| Embedding | P1，tabular 高基数 |
| ResidualConnection | 通过 `skip_connections` 边表达，非独立节点 type |
| LSTM / Transformer | 二期 |

## 校验

- DSL 白名单 ⊆ 本表 keys；否则 M4 `COMPILE_ERROR`
- `BatchNorm1d.num_features` 必须等于上游 `Linear.out_features`
