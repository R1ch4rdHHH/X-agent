# Model Zoo v2：参考库 + 编码通道

> 状态：**已实现**（2026-06-02，WS-A–WS-G）
> 取代 v1「ModelSpec 为唯一 IR、模板定拓扑不可改代码」的僵化用法。

## 哲学

| v1（旧） | v2（新） |
|----------|----------|
| ModelSpec + mutator 是唯一合法结构 | **Catalog** 提供参考 starter + default_config |
| LLM 只修 compile 失败的 model.py | **编码通道**：LLM 可 patch `model.py` + train 白名单函数 |
| Review 写 `hyperparams.heads` | Review 写 **`model_config`** + `coding_brief` |
| 基线禁用 LLM | **基线可用 LLM**，配额更严 |

## 双通道

1. **快速通道**（`use_starter: as_is | config_only`）：拷贝 starter，合并 config，无 LLM。
2. **编码通道**（`llm_patch | llm_rewrite`）：物化后由 `llm_coding` synth/repair，受 **deviation 配额** 约束；`on_exceed: reject`。

## 目录

```
src/xagent/models/catalog/
  <template_id>/
    meta.yaml
    default_config.yaml
    starter/
      model.py
      train.py
      model_config.yaml
    skills/MODIFY.md
    skills/VALIDATE.md
```

## 数据流

```
Review/M3 → model_config + coding_brief
    → materialize_bundle (starter + manifest)
    → [code] bundle_from_catalog (LLM)
    → repair_until_valid (L0–L4)
    → M8
    → experiment_lineage
```

字段表见 [MODEL_CODING_FIELDS.md](../schemas/MODEL_CODING_FIELDS.md)。
