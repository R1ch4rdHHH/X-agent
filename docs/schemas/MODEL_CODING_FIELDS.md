# Model Coding 接口字段表（一页）

> `on_exceed` 默认 **`reject`**（超出偏离配额拒绝写入，不降级 fast 通道）。  
> 与 [INTERFACE_CONTRACTS.md](../INTERFACE_CONTRACTS.md) 对齐；实现见 `xagent.models.model_config`。

---

## 1. SearchDirective（扩展）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| directive_id | int | ✅ | 单调递增 |
| action | enum | ✅ | `generate_initial` \| `generate_variants` \| `mutate` |
| target | enum | ✅ | MVP 固定 `nn` |
| count | int | ✅ | 本轮候选数 |
| strategy | str | | 搜索策略标签 |
| mutation_focus | str | | 兼容旧 mutator 关键词；**不再**用于 `heads` |
| hyperparams | dict | | 训练超参（lr、batch_size）；**不含** model 结构 |
| **model_config** | object | | **v2 主 IR**：见 §2；Review/M6 优先消费 |
| **coding_brief** | str | | 编码通道自然语言意图 |
| constraints | dict | | `must_include` 等 |
| rationale | str | ✅ | 审计 |
| proposal_brief | str | | UI 摘要 |

**废弃（勿再写）**：`hyperparams.heads`、`hyperparams.model_mutations` → 并入 `model_config`。

---

## 2. model_config（`api_version: model_config/v1`）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| api_version | str | ✅ | 固定 `model_config/v1` |
| template_id | str | ✅ | catalog 模板 id，如 `dragonnet_v1` |
| channel | enum | | `auto` \| `fast` \| `code` |
| use_starter | enum | | `as_is` \| `config_only` \| `llm_patch` \| `llm_rewrite` |
| name | str | | bundle 名，默认 `zoo_{directive_id}_{i}` |
| input | object | | `dim`, `out_dim` |
| training | object | | `loss_ref`, `epochs`, `learning_rate`… |
| causal | object | | uplift：`treatment_column`, `outcome_column`, `treatment_values` |
| evaluation | object | | `primary_metric`, `uplift_score`, `y_true_layout` |
| coding_brief | str | | 与 directive 可二选一；merge 时 directive 优先 |
| deviation | object | | **系统回填**：level, files_touched, lines_changed, rationale |

### evaluation 常用值

| 字段 | 示例 | 说明 |
|------|------|------|
| uplift_score | `mu1_minus_mu0` | 从 forward dict 取 uplift 分的规则 id |
| y_true_layout | `[outcome, treatment]` | custom_cost / Qini 输入列顺序 |

---

## 3. review_search_guidance.json

| 字段 | 类型 | 说明 |
|------|------|------|
| suggested_action | str | 下一轮 `SearchDirective.action` |
| strategy | str | |
| mutation_focus | str | 兼容；结构变更请写 `model_config` |
| proposal_brief | str | |
| rationale | str | |
| count | int | |
| **model_config** | object | **v2 主路径**；apply 后 merge 进 directive |
| **coding_brief** | str | |
| model_mutations | list | 快速通道 mutator；与 `model_config.use_starter=config_only` 配合 |
| hyperparams | dict | 仅训练超参（lr/batch） |
| applied_at | ISO8601 | |
| source | str | `review_chat` |

---

## 4. editable_manifest.json（bundle 内，物化时写入）

| 字段 | 类型 | 说明 |
|------|------|------|
| template_id | str | |
| model_py | str | 固定 `full` |
| train_py.functions | list[str] | 可 patch 的函数名 |
| train_py.frozen | list[str] | 禁止改动，默认 `main` |

---

## 5. experiment_lineage（artifact / metadata.json 扩展）

| 字段 | 类型 | 说明 |
|------|------|------|
| template_id | str | catalog 溯源 |
| model_config_snapshot | object | 当轮 config 快照 |
| channel | str | 实际通道 `fast` \| `code` |
| use_starter | str | |
| deviation.level | enum | `none` \| `patch` \| `partial_train` \| `full_train` \| `rewrite_model` |
| deviation.files_touched | list[str] | 如 `model.py`, `train.py:_collect_eval` |
| deviation.lines_changed | int | |
| deviation.rationale | str | LLM 必填（code 通道） |
| parent_experiment_id | str | |
| directive_id | int | |

---

## 6. config.yaml → model_coding.deviation

| 字段 | 默认 | 说明 |
|------|------|------|
| on_exceed | **reject** | `reject` \| `fallback_fast` \| `human_review_flag` |
| baseline.max_lines_model_py | 60 | |
| baseline.max_lines_train_hooks | 40 | |
| baseline.max_level | patch | |
| search.max_lines_model_py | 120 | |
| search.max_lines_train_hooks | 80 | |
| search.max_level | partial_train | |
| require_rationale | true | code 通道 |

---

## 7. 验证梯（Verifier Ladder）

| 级别 | 检查 |
|------|------|
| L0 | AST + 安全；train 仅 manifest 白名单函数体变更 |
| L1 | py_compile |
| L2 | `train.py --dry_run` |
| L3 | Task 契约（uplift 需 treatment、evaluation 对齐 catalog） |
| L4 | 短训 smoke（可选） |

失败：repair 重试（配额内）；`on_exceed=reject` 时拒绝写入。
