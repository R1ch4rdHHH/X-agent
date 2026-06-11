# M3 图架构设计智能体

## 职责

根据 **SearchDirective** 生成或变异 **ArchitectureDSL** 列表；变异由 LLM 在语义层完成（Insert/Delete/Replace/Connect），不硬编码算子库。

## DSL 模型（Pydantic，实现期 `shared/dsl_models.py`）

```python
class NodeParams(BaseModel):
    type: str      # Conv2d, Linear, BatchNorm, ReLU, ...
    params: dict[str, Any]

class Node(BaseModel):
    id: str
    params: NodeParams

class ArchitectureDSL(BaseModel):
    name: str
    nodes: list[Node]
    edges: list[tuple[str, str]]           # [from_id, to_id]
    skip_connections: list[tuple[str, str]] = []
    submodules: dict[str, "ArchitectureDSL"] = {}
```

完整约束见 [schemas/architecture_dsl.schema.md](../schemas/architecture_dsl.schema.md)。

## SearchDirective 消费

| action | 行为 |
|--------|------|
| `generate_initial` | 忽略 base，按 manifest/M2 生成 count 个 |
| `generate_variants` | 基于 `base_experiment` 的 DSL 做多样化 |
| `mutate` | 聚焦 `strategy` / M6c `mutation_focus` |

**constraints**：

- `must_include`: 节点 type 列表
- `max_nodes`, `max_params`（估算可由 M4 dry_run 反馈）

## LLM 提示词结构

1. DSL 规范（YAML 示例）
2. Task Spec 摘要 + **M2 `nn_input_schema`**（`input_dim`、特征列、rationale；入口层 `in_features` 须与此一致）
3. Directive 全文
4. 可选：M5a 检索到的 top-k 洞察
5. 输出：仅 YAML 列表，无 markdown 包裹

## 输出

`list[ArchitectureDSL]` → 序列化为 `dsl_yaml` 字符串存入 M10。

## 接口

`generate_architectures(directive: SearchDirective) -> list[ArchitectureDSL]`

## 失败处理

- Pydantic 校验失败 → 重试 1 次（temperature↑）
- 仍失败 → 上报 M6，`DSL_INVALID`

## 测试要点

- 固定 directive + Mock LLM → 合法 DSL
- 环检测：edges 需 DAG（M4 拓扑排序前可预检）

## 依赖

- M6 SearchDirective
- M10（加载 base_experiment 的 dsl_yaml）
- M5a insights（可选检索）
