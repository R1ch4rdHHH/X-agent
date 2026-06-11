# AI Generated Start
"""Bootstrap catalog entries for templates without hand-written starter dirs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_CATALOG_ROOT = Path(__file__).resolve().parent

# template_id -> source catalog dir (reuse starter)
_ALIASES: dict[str, str] = {
    "pt_shards_mmoe_v1": "dragonnet_v1",
}

# template_id -> (paradigm, label, causal flag)
_TEMPLATE_META: dict[str, tuple[str, str, bool]] = {
    "tarnet_v1": ("causal", "TARNet", True),
    "tlearner_v1": ("causal", "T-Learner", True),
    "slearner_v1": ("causal", "S-Learner", True),
    "cfrnet_v1": ("causal", "CFRNet", True),
    "wide_deep_v1": ("discriminative", "Wide & Deep", False),
    "tab_resnet_v1": ("discriminative", "Tabular ResNet", False),
    "vae_tabular_v1": ("generative", "表格 VAE", False),
}


def resolve_catalog_dir(template_id: str) -> Path | None:
    direct = _CATALOG_ROOT / template_id
    if direct.is_dir() and (direct / "meta.yaml").exists() and (direct / "starter" / "model.py").exists():
        return direct
    if direct.is_dir() and (direct / "meta.yaml").exists():
        alias_src = _ALIASES.get(template_id)
        if alias_src and (_CATALOG_ROOT / alias_src / "starter" / "model.py").exists():
            return _CATALOG_ROOT / alias_src
    alias = _ALIASES.get(template_id)
    if alias:
        alt = _CATALOG_ROOT / alias
        if alt.is_dir():
            stub = direct
            stub.mkdir(parents=True, exist_ok=True)
            if not (stub / "meta.yaml").exists():
                import yaml

                (stub / "meta.yaml").write_text(
                    yaml.safe_dump(
                        {
                            "template_id": template_id,
                            "label": f"{template_id} (alias)",
                            "alias_of": alias,
                            "paradigms": ["causal"],
                            "task_types": ["binary_classification"],
                        },
                        allow_unicode=True,
                    ),
                    encoding="utf-8",
                )
            return alt
    if template_id in _TEMPLATE_META:
        return ensure_bootstrapped(template_id)
    return None


def ensure_bootstrapped(template_id: str) -> Path:
    """Create minimal meta + default_config + copy dragonnet/mlp starter if missing."""
    target = _CATALOG_ROOT / template_id
    if (target / "meta.yaml").exists() and (target / "starter" / "model.py").exists():
        return target
    info = _TEMPLATE_META.get(template_id)
    if not info:
        raise FileNotFoundError(template_id)
    paradigm, label, causal = info
    target.mkdir(parents=True, exist_ok=True)
    src_starter = _CATALOG_ROOT / ("dragonnet_v1" if causal else "mlp_classifier_v1") / "starter"
    starter = target / "starter"
    starter.mkdir(parents=True, exist_ok=True)
    for name in ("model.py", "train.py"):
        text = (src_starter / name).read_text(encoding="utf-8")
        text = text.replace("dragonnet_v1", template_id).replace("mlp_classifier_v1", template_id)
        (starter / name).write_text(text, encoding="utf-8")
    meta: dict[str, Any] = {
        "template_id": template_id,
        "label": label,
        "paradigms": [paradigm],
        "task_types": ["binary_classification", "regression"],
        "phase": "P1",
        "editable": {
            "model_py": "full",
            "train_py": {
                "functions": ["_batch_xy", "_unwrap_logits", "_uplift_score_from_out", "_collect_eval"]
                if causal
                else ["_unwrap_logits", "_collect_eval"],
                "frozen": ["main"],
            },
        },
    }
    if causal:
        meta["capabilities"] = {
            "note": f"{label} 因果模板；uplift 评估见 evaluation.uplift_score，非 ModelSpec heads 键。",
        }
    (target / "meta.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True), encoding="utf-8")
    default_cfg: dict[str, Any] = {
        "api_version": "model_config/v1",
        "template_id": template_id,
        "channel": "auto",
        "use_starter": "config_only",
        "input": {"dim": 8, "out_dim": 1},
        "training": {"learning_rate": 0.001, "epochs": 5},
    }
    if causal:
        default_cfg["training"]["loss_ref"] = "dragonnet_factual" if template_id == "dragonnet_v1" else "causal_factual"
        default_cfg["causal"] = {
            "treatment_column": "treatment",
            "outcome_column": "outcome",
            "treatment_values": [0, 6],
        }
        default_cfg["evaluation"] = {
            "primary_metric": "custom_cost",
            "uplift_score": "mu1_minus_mu0",
            "y_true_layout": ["outcome", "treatment"],
        }
    (target / "default_config.yaml").write_text(
        yaml.safe_dump(default_cfg, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    skills = target / "skills"
    skills.mkdir(exist_ok=True)
    (skills / "MODIFY.md").write_text(f"# {label} MODIFY\n\n见 model-zoo-modify skill。\n", encoding="utf-8")
    (skills / "VALIDATE.md").write_text(f"# {label} VALIDATE\n\nL0–L4 见 model-zoo-validate skill。\n", encoding="utf-8")
    examples = target / "examples"
    examples.mkdir(exist_ok=True)
    if causal:
        (examples / "uplift_t0_t6.yaml").write_text(
            yaml.safe_dump(
                {
                    "causal": {"treatment_values": [0, 6]},
                    "evaluation": {"uplift_score": "mu1_minus_mu0"},
                    "coding_brief": "评估 Qini 仅 t in {0,6}；勿写 ModelSpec heads。",
                },
                allow_unicode=True,
            ),
            encoding="utf-8",
        )
    return target


def bootstrap_all() -> list[str]:
    created = []
    for tid in list(_TEMPLATE_META.keys()) + list(_ALIASES.keys()):
        try:
            ensure_bootstrapped(tid) if tid in _TEMPLATE_META else None
            if resolve_catalog_dir(tid):
                created.append(tid)
        except Exception:
            continue
    for tid in _ALIASES:
        if resolve_catalog_dir(tid):
            created.append(tid)
    return sorted(set(created))
# AI Generated End
