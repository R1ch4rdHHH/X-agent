# Model Zoo 规划（模板库 + 积木 + 可定制变异）

> 状态：**已实现**（2026-05-26，P0–P2 核心：`src/xagent/models/`，M6/Review 接线，单测见 `tests/unit/test_model_zoo_*.py`）  
> 目标：在 X-Agent 内提供**常见任务范式下的模型模板**，并支持在模板上的**确定性自定义**（如 MLP → MoE、堆叠 ResBlock、加宽/加深），与 M3/M4/M6/Review 搜索环对接。

---

## 0. 设计原则

| 原则 | 说明 |
|------|------|
| **模板定拓扑，积木填槽位** | DragonNet / ResNet18 等「图结构」由模板代码固定；LLM/用户只改 `slots`，避免因果多头被改坏 |
| **ModelSpec 为唯一 IR** | 复杂模型不用扁平 `ArchitectureDSL`；简单 MLP 可保留 DSL 作为快捷路径 |
| **变异可复现** | 每次修改 = `mutator` + `params` + `parent_model_spec_id`，写入实验 lineage |
| **任务契约驱动** | `task_spec.modeling_paradigm` + `task_type` 决定可用模板与 loss |
| **分阶段交付** | 生成式 / 大模型 MoE 放 P2+；P0–P1 以表格判别式 + 表格因果为主 |

---

## 1. 四层架构

```
xagent.models/
  blocks/       # nn.Module 积木（MoE、MLP、ResBlock、VAE encoder…）
  templates/    # 拓扑 + 命名 slots（dragonnet_v1、mlp_classifier_v1…）
  mutators/     # replace_slot、stack、widen、swap_head…
  spec.py       # ModelSpec Pydantic
  compile/      # ModelSpec → code_bundle
  registry.py   # 注册表 + 校验 + 列举给 M3/前端
```

**数据流**：M2 Manifest 选默认模板 → M3/M6/Review 应用 mutator → M4 编译 → M8 训练。

---

## 2. 任务范式与模板矩阵（常见模型库）

### 2.1 判别式 · 表格（tabular）— **P0 优先**

| template_id | 适用 task_type | 说明 | 可替换 slots | 典型 mutators |
|-------------|----------------|------|--------------|---------------|
| `mlp_classifier_v1` | binary/multiclass | 多层 MLP 分类 | `backbone` | → MoE、+ResBlock、widen、deepen |
| `mlp_regressor_v1` | regression | MLP 回归 | `backbone` | 同上 |
| `mlp_multitask_v1` | 多列目标 | 共享 backbone + 多头 | `backbone`, `heads.*` | 增删 head |
| `ft_transformer_v1` | tabular 分类/回归 | FT-Transformer 风格（P1） | `encoder` | 层数、dim、heads |
| `tab_resnet_v1` | 分类/回归 | MLP stem + ResBlock1d 堆叠 | `stem`, `res_stack`, `head` | stack Res、stem→MoE |
| `wide_deep_v1` | 分类 | Wide linear + Deep MLP | `deep`, `wide` | deep→MoE |
| `dcn_v1` | 分类/回归 | Deep & Cross（P1） | `cross`, `deep` | cross 层数 |

**ML 基线（非 NN）**：继续 `train_xgboost` / 未来 `lightgbm`、`logistic`，不走 ModelSpec。

### 2.2 判别式 · 图像 — **P1**

| template_id | 适用 | 说明 | slots |
|-------------|------|------|-------|
| `cnn_small_v1` | 图像分类 | 浅 CNN（现有 DSL 延伸） | `features`, `head` |
| `resnet18_v1` | 图像分类 | ResNet18 backbone + FC | `backbone`, `head` |
| `efficientnet_b0_v1` | 图像分类 | 轻量 backbone（P2） | `backbone`, `head` |

图像模板要求 `task_spec.data.modality: image` 与 `input_shape`。

### 2.3 因果 /  uplift — **P0–P1**

| template_id | 适用 | 说明 | slots | 备注 |
|-------------|------|------|-------|------|
| `dragonnet_v1` | causal（ITE/ATE） | π + μ0 + μ1 | `representation` | **repr: MLP→MoE** |
| `tarnet_v1` | causal | 双塔 + head | `tower_shared`, `tower_t`, `tower_c` | |
| `cfrnet_v1` | causal | 表示 + IPM 正则 | `representation` | 需 MMD loss |
| `slearner_v1` | causal | 单模型 Y~X,T | `backbone` | 简单基线 |
| `tlearner_v1` | causal | T=0/1 各一模型 | `model_0`, `model_1` | |
| `xlearner_v1` | causal | 三阶段（P2） | 多 slot | |
| `causalforest_proxy_v1` | causal | NN 近似 CF（P2） | `backbone` | |

**task_spec 扩展**：

```yaml
modeling_paradigm: causal
causal:
  treatment_column: T
  outcome_column: Y
  covariate_columns: auto
  estimand: ate   # ate | cate | policy
```

### 2.4 生成式 — **P2 仅表格 VAE（已确认）**

| template_id | 类型 | 说明 | slots | 阶段 |
|-------------|------|------|-------|------|
| `vae_tabular_v1` | **表格 VAE（首期唯一）** | 编码-解码重建 + 可选条件 | `encoder`, `decoder` | P2 |

**不在首期做**：图像 VAE、GAN、扩散、LLM adapter（记入 P3  backlog）。

生成式需 `modeling_paradigm: generative` 与独立 `train_generative.py.j2`（与当前判别式 train 分离）。

### 2.5 排序 / 多标签 / 其他 — **P2**

| template_id | 适用 |
|-------------|------|
| `mlp_multilabel_v1` | multilabel |
| `mlp_ranking_v1` | learning to rank（pairwise） |

---

## 3. 积木库（Blocks）清单

### 3.1 通用

| block_id | 类名 | 用途 |
|----------|------|------|
| `mlp_stack` | MLPStack | Linear→BN→ReLU→Dropout 重复 |
| `moe_tabular` | TabularMoE | Top-K 路由 + experts |
| `resblock1d_stack` | ResBlock1dStack | 向量特征 ResNet 块 |
| `resblock2d` | ResBlock2d | 图像 Res 块 |
| `dropout_head` | DropoutHead | 分类/回归头 |
| `linear_head` | LinearHead | 单线性层 |

### 3.2 因果专用

| block_id | 用途 |
|----------|------|
| `causal_repr` | 表示层（默认 MLP，可被 MoE 替换） |
| `propensity_head` | π(x) |
| `mu_head` | μ0/μ1 回归头 |

### 3.3 生成式专用（P2+）

| block_id | 用途 |
|----------|------|
| `gaussian_encoder` | VAE encoder 出 μ, logσ |
| `mlp_decoder` | 重建解码 |
| `mlp_denoiser` | 扩散 denoiser step |

每个 block 在 `registry.py` 中注册：**参数 schema（JSON Schema）**、**输入/输出 dim 规则**、**兼容的 slot 类型**。

---

## 4. ModelSpec 示例

### 4.1 分类：MLP → MoE

```yaml
api_version: model_spec/v1
name: iris_mlp_moe
template_id: mlp_classifier_v1
input: { dim: 4 }
slots:
  backbone:
    block: moe_tabular
    params:
      num_experts: 4
      top_k: 2
      expert_hidden: [64, 32]
      gate_hidden: 32
heads:
  classifier: { block: linear_head, params: { out_features: 3 } }
training:
  loss_ref: classification_default
```

### 4.2 因果：DragonNet + MoE 表示层

```yaml
template_id: dragonnet_v1
slots:
  representation:
    block: moe_tabular
    params: { num_experts: 8, top_k: 2, expert_hidden: [256, 128] }
training:
  loss_ref: dragonnet_factual
  loss_weights: { factual: 1.0, propensity: 1.0, targeted: 1.0 }
```

### 4.3 回归 + Res 堆叠

```yaml
template_id: tab_resnet_v1
slots:
  stem:   { block: mlp_stack, params: { hidden_dims: [128] } }
  res_stack: { block: resblock1d_stack, params: { num_blocks: 4, width: 128 } }
  head:   { block: linear_head, params: { out_features: 1 } }
```

---

## 5. 变异算子（自定义修改）

| mutator_id | 作用 | 示例 |
|------------|------|------|
| `replace_slot` | 槽位换积木 | `representation`: mlp_stack → moe_tabular |
| `stack_after` | 在某 slot 后追加 | backbone 后 +2 ResBlock |
| `widen` | 隐藏维 ×factor | expert_hidden ×1.5 |
| `deepen` | 增加层数 | mlp_stack +1 layer |
| `add_expert` | MoE 专家 +1 | num_experts: 4→5 |
| `change_topk` | MoE top_k | 2→1 |
| `swap_template` | 换模板（需兼容检查） | mlp_classifier → dragonnet（需 causal spec） |
| `set_head` | 换输出头 | 多分类 out_features |
| `freeze_slot` | 冻结子模块（P2） | 只训 head |

**用户 / Review 自然语言 → 结构化 mutator**（M5b+）：

```json
{
  "model_mutations": [
    {
      "op": "replace_slot",
      "slot": "representation",
      "block": "moe_tabular",
      "params": { "num_experts": 4, "top_k": 2 }
    }
  ]
}
```

---

## 6. 注册表 API（给 M3 / Web / Review）

```python
list_templates(task_type, paradigm) -> list[TemplateMeta]
list_blocks() -> list[BlockMeta]
list_mutators() -> list[MutatorMeta]
validate_model_spec(spec, task_spec) -> ValidationResult
apply_mutations(spec, mutations) -> ModelSpec
compile_model_spec(spec, task_spec, out_dir) -> code_bundle
```

`TemplateMeta` 含：中文描述、默认 slots、允许的 mutators、需要的 `task_spec` 字段。

---

## 7. 与 X-Agent 模块对接

| 模块 | 变更 |
|------|------|
| M1 task_spec | `modeling_paradigm`、`causal.*`、`data.modality` |
| M2 manifest | baselines 支持 `model_spec` 字段 |
| M3 | 输出 `ModelSpec` + mutations；prompt 只选 registry 内 id |
| M4 | `compile_model_spec()`；保留 `compile_dsl()` 兼容 |
| M5 review | `review_search_guidance.model_mutations[]` |
| M6 directive | `mutation_focus.slot`、`mutation_focus.op` |
| M10 | 存 `model_spec_yaml`、`mutation_diff` |
| Web | 模板 picker、slot 编辑器、mutator 预览 |

---

## 8. 实施阶段

| 阶段 | 模板 | 积木 | 变异 |
|------|------|------|------|
| **P0** | mlp_classifier, mlp_regressor | mlp_stack, linear_head | replace_slot, widen |
| **P1** | dragonnet, tarnet, tab_resnet | moe_tabular, resblock1d | stack_after, add_expert |
| **P2** | ft_transformer, vae_tabular, resnet18 | 扩展 blocks | swap_template |
| **P3** | gan_tabular, llm_adapter | — | freeze_slot |

---

## 9. 验收标准

1. Registry 可列出 ≥10 个模板（含分类/回归/因果各 ≥2）。  
2. 任意 `mlp_*` 上执行 `replace_slot(backbone→moe)` 可编译、dry_run、训练。  
3. `dragonnet_v1` + MoE repr 在合成因果数据上 loss 下降。  
4. Review 写入 `model_mutations` 后下一轮搜索使用新 ModelSpec。  
5. 实验谱系记录 `parent_model_spec` + `mutations` JSON。

---

## 10. 已确认决策（2026-05-27）

| # | 决策 |
|---|------|
| 1 | 生成式 **P2 只做表格 `vae_tabular_v1`**，不做图像 VAE |
| 2 | **暂不允许** `data_lake/model_zoo/` 用户外挂模板；仅内置 `xagent.models` registry |
| 3 | 模板选择：**自动**（`task_type` + `modeling_paradigm`）+ **可选手动** `task_spec.model.template_id` |
| 4 | 与外部项目 **零依赖**；MoE/因果/VAE 均在仓库内实现 |

实现入口：`xagent.models.template_resolve.resolve_template_id()`。

---

## 11. 模型代码报错 · LLM 自动修复（已实现规格）

**场景**：M4 编译 / `dry_run` 失败（`model.py` 语法、维度、forward 等）。

| 规则 | 说明 |
|------|------|
| 交互上限 | **3 次** LLM 修复（`config.code_repair.max_llm_repairs`） |
| 可改文件 | **仅 `model.py`**（禁止改 `train.py`、`task_spec.yaml` 等） |
| 修复后 | 只重新 `validate_bundle`（不覆盖 LLM 改过的 `model.py`） |
| 3 次仍失败 | 记录 `activity.log` → **重新开始 Modifier 阶段**（重新调用 M3 `generate_architectures`） |
| 阶段重试上限 | `max_stage_retries`（默认 1） |
| 仍失败 | 抛出 `CompileRepairExhausted`，**不再静默回退**到 fallback MLP |

配置示例见 `config.yaml.example` 的 `code_repair` 段。

实现：`xagent.m4_codegen.code_repair`；Agent Loop 在 `_compile_with_retry` 中接入。

---

## 附录 A：task_type → 默认模板（自动选择）

| task_type | modeling_paradigm | default template |
|-----------|-------------------|------------------|
| binary_classification | discriminative | mlp_classifier_v1 |
| multiclass_classification | discriminative | mlp_classifier_v1 |
| regression | discriminative | mlp_regressor_v1 |
| binary_classification | causal | dragonnet_v1 |
| regression | causal | dragonnet_v1 |
| * | generative | vae_tabular_v1 |

**手动指定**（优先于上表）：

```yaml
model:
  template_id: dragonnet_v1
```

## 附录 B：slot 命名约定

- `backbone` / `representation`：共享表示  
- `head` / `heads.<name>`：任务头  
- `stem` + `res_stack`：分阶段堆叠  
- 因果模板禁止改 `heads` 除非 mutator 显式 `set_head`
