# M4 代码生成与验证器

## 职责

将 ArchitectureDSL 编译为可执行 **Code Bundle**，并通过语法检查与安全扫描、dry_run 验证。

**不负责** Tabular 输入维度推断（ADR-009）：`in_features` 由 M2 LLM 写入 DSL，M3 变异时保持与 `nn_input_schema` 一致；M4 仅按 DSL 字面量生成代码。

**不负责** ML 基线（ADR-010）：`type: ml`（XGBoost 等）不调用本模块；由 M8 独立 runner 执行。

## 流程

```text
DSL → 拓扑排序 → Jinja2(model.py) → Jinja2(train.py)
    → py_compile → M12 AST → subprocess dry_run → bundle 目录
```

## 1. 节点映射表 NODE_MAP

**M0 冻结清单**：见 [schemas/node_map_mvp.schema.md](../schemas/node_map_mvp.schema.md)（tabular MLP + 简单 CNN）。

未知 type → `COMPILE_ERROR`。`BatchNorm1d` 为 tabular MVP 必需项。

## 2. model.py 模板要点

- `__init__`：按 nodes 实例化模块
- `forward`：按拓扑序执行；`skip_connections` 用 cache dict + `torch.cat` / `+`
- 多输入/输出：首期仅支持单输入 DAG

## 3. train.py 模板要点

- 读取 `task_spec.yaml`（bundle 内 symlink 或 copy）
- 解析 `cost_function_definition`：**受控** `eval`（仅允许 math/torch 子集，或由 M8 预编译）
- 支持 PyTorch Lightning 或纯 PyTorch（配置项）
- 打印规范行：`eval/cost: {value}` 供 M8 解析

## 4. 验证步骤

| 步骤 | 工具 | 失败 |
|------|------|------|
| 语法 | py_compile | COMPILE_ERROR |
| 安全 | M12 AST | AST_SECURITY_VIOLATION |
| dry_run | `python train.py --dry_run` | COMPILE_ERROR，30s 超时 |

## 输出目录结构

```text
code_bundle/{experiment_id}/
  model.py
  train.py
  requirements.txt    # 模板下界；M8 成功后以 pip freeze 覆盖写入 model_bundle（ADR-012）
  task_spec.yaml
  metadata.json    # dsl hash, params
```

## 接口

`compile_and_validate(dsl, task_spec, output_dir) -> code_bundle_path`

## 测试要点

- 简单 MLP DSL → dry_run 通过
- 非法环/未知节点 → 明确错误
- skip connection 拼接维度不匹配 → 捕获

## 依赖

- M12 `scan_code(path) -> list[violation]`
- Task Spec（M1）
