# 包目录命名（实现期 vs 完成后重命名）

## 实现阶段（组 A～E）

沿用规划中的 **`m{N}_*` 目录**，与 `docs/modules/M0N_*.md` 一一对应，便于对照规格。

## MVP 完成后（计划重命名）

| 当前路径 | 目标路径（按功能） |
|----------|-------------------|
| `m1_task/` | `task_definition/` |
| `m2_meta/` | `meta_analysis/` |
| `m3_arch/` | `architecture_design/` |
| `m4_codegen/` | `code_generation/` |
| `m5_reflect/` | `reflection/` |
| `m6_search/` | `search_controller/` |
| `m7_dispatch/` | `task_dispatch/` |
| `m8_sandbox/` | `training_sandbox/` |
| `m9_registry/` | `model_registry/` |
| `m11_workflow/` | `workflow/` |
| `m12_security/` | `monitoring_security/` |
| `shared/stores/` | 保持或并入 `metadata_lake/` |

重命名时同步更新：`pyproject.toml`、测试 import、`.cursor/rules`、`docs/ARCHITECTURE.md`。

---

*状态：已记录，待 E 完成后执行。*
