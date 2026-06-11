# AI Generated Start
"""Resolve Model Zoo template_id from task_spec (manual override or auto map)."""

from __future__ import annotations

import re
from typing import Any

# (modeling_paradigm, task_type) -> default template_id
_AUTO_TEMPLATE: dict[tuple[str, str], str] = {
    ("discriminative", "binary_classification"): "mlp_classifier_v1",
    ("discriminative", "multiclass_classification"): "mlp_classifier_v1",
    ("discriminative", "regression"): "mlp_regressor_v1",
    ("causal", "binary_classification"): "dragonnet_v1",
    ("causal", "regression"): "dragonnet_v1",
    ("generative", "regression"): "vae_tabular_v1",
    ("generative", "binary_classification"): "vae_tabular_v1",
}

# Human-facing architecture names -> template_id
_ARCHITECTURE_ALIASES: dict[str, str] = {
    "wide_and_deep": "wide_deep_v1",
    "wide_deep": "wide_deep_v1",
    "wide&deep": "wide_deep_v1",
    "wideanddeep": "wide_deep_v1",
    "mlp": "mlp_classifier_v1",
    "mlp_classifier": "mlp_classifier_v1",
    "mlp_regressor": "mlp_regressor_v1",
    "tab_resnet": "tab_resnet_v1",
    "resnet": "tab_resnet_v1",
    "dcn": "dcn_v1",
    "ft_transformer": "ft_transformer_v1",
    "transformer": "ft_transformer_v1",
    "multilabel": "mlp_multilabel_v1",
    "resnet18": "resnet18_v1",
    "cnn": "cnn_small_v1",
    "dragonnet": "dragonnet_v1",
    "tarnet": "tarnet_v1",
    "cfrnet": "cfrnet_v1",
    "vae": "vae_tabular_v1",
    "vae_tabular": "vae_tabular_v1",
}


def _normalize_arch_key(architecture: str) -> str:
    s = str(architecture or "").strip().lower()
    s = re.sub(r"[\s\-&]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s


def architecture_to_template_id(architecture: str) -> str | None:
    """Map model.architecture alias to template_id, or None if unknown."""
    key = _normalize_arch_key(architecture)
    if not key:
        return None
    if key in _ARCHITECTURE_ALIASES:
        return _ARCHITECTURE_ALIASES[key]
    if key.endswith("_v1") and key in {t for t in _ARCHITECTURE_ALIASES.values()}:
        return key
    return None


def list_architecture_aliases() -> list[dict[str, str]]:
    """For prompts: alias -> template_id (deduped by template)."""
    seen: set[str] = set()
    out: list[dict[str, str]] = []
    for alias, tid in sorted(_ARCHITECTURE_ALIASES.items()):
        if tid in seen:
            continue
        seen.add(tid)
        out.append({"architecture": alias, "template_id": tid})
    return out


def list_template_defaults() -> dict[str, dict[str, str]]:
    """For UI / docs: paradigm -> task_type -> template_id."""
    out: dict[str, dict[str, str]] = {}
    for (paradigm, task_type), tid in _AUTO_TEMPLATE.items():
        out.setdefault(paradigm, {})[task_type] = tid
    return out


def resolve_template_id(task_spec: dict[str, Any]) -> str:
    """Manual template_id wins; then architecture alias; else auto from paradigm + task_type."""
    model = task_spec.get("model") or {}
    manual = (model.get("template_id") or task_spec.get("template_id") or "").strip()
    if manual:
        return manual
    arch = (model.get("architecture") or "").strip()
    if arch:
        tid = architecture_to_template_id(arch)
        if tid:
            return tid
    paradigm = str(
        task_spec.get("modeling_paradigm") or model.get("paradigm") or "discriminative"
    )
    task_type = str(task_spec.get("task_type") or "binary_classification")
    if task_type == "multiclass":
        task_type = "multiclass_classification"
    return _AUTO_TEMPLATE.get((paradigm, task_type), "mlp_classifier_v1")
# AI Generated End
