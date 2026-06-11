# AI Generated Start
"""Baseline strategy — same Model Zoo as search, zero mutations (round 0)."""

from __future__ import annotations

from typing import Any

from xagent.m2_meta.manifest import _allows_tensor_manifest
from xagent.models.registry import list_templates
from xagent.models.template_resolve import resolve_template_id


def default_baseline_strategy(
    project_id: str,
    task_spec: dict[str, Any],
    *,
    manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Default baseline_strategy for manifest (P1/P2 knobs)."""
    manifest = manifest or {}
    paradigm = str(
        task_spec.get("modeling_paradigm") or task_spec.get("model_paradigm") or "discriminative"
    )
    tensor = _allows_tensor_manifest(project_id)
    causal = paradigm == "causal"
    bias = str(manifest.get("modeling_bias") or "hybrid")
    nn_template = _resolve_nn_template_id(task_spec, manifest)
    template_ids = list((manifest.get("baseline_strategy") or {}).get("nn", {}).get("template_ids") or [])
    if not template_ids:
        template_ids = [nn_template]
    return {
        "nn": {
            "template_id": "auto",
            "template_ids": template_ids,
            "use_catalog_default": True,
            "mutations": [],
            "count": len(template_ids),
        },
        "ml": {
            "enabled": _ml_enabled_default(tensor=tensor, causal=causal, modeling_bias=bias),
            "runner": "train_xgboost",
            "config": {"max_depth": 4, "n_estimators": 20},
        },
        "tensor_only": {"drop_ml": tensor},
    }


def _resolve_nn_template_id(task_spec: dict[str, Any], manifest: dict[str, Any]) -> str:
    strategy = manifest.get("baseline_strategy") or {}
    nn = strategy.get("nn") if isinstance(strategy.get("nn"), dict) else {}
    tid = str(nn.get("template_id") or "auto").strip()
    if tid and tid != "auto":
        return tid
    return resolve_template_id(task_spec)


def _ml_enabled_default(*, tensor: bool, causal: bool, modeling_bias: str) -> bool:
    if tensor or causal:
        return False
    if modeling_bias == "nn_friendly":
        return False
    return True


def _ml_enabled(
    project_id: str,
    task_spec: dict[str, Any],
    manifest: dict[str, Any],
    strategy: dict[str, Any],
) -> bool:
    ml = strategy.get("ml") if isinstance(strategy.get("ml"), dict) else {}
    if ml.get("enabled") is False:
        return False
    if strategy.get("tensor_only", {}).get("drop_ml") or _allows_tensor_manifest(project_id):
        return False
    paradigm = str(
        task_spec.get("modeling_paradigm") or task_spec.get("model_paradigm") or "discriminative"
    )
    if paradigm == "causal":
        return bool(ml.get("enabled_for_causal", False))
    bias = str(manifest.get("modeling_bias") or "hybrid")
    if bias == "nn_friendly":
        return bool(ml.get("enabled_when_nn_friendly", False))
    return bool(ml.get("enabled", True))


def _filter_template_ids(task_spec: dict[str, Any], template_ids: list[str]) -> list[str]:
    paradigm = str(
        task_spec.get("modeling_paradigm") or task_spec.get("model_paradigm") or "discriminative"
    )
    tt = str(task_spec.get("task_type") or "binary_classification")
    if tt == "multiclass":
        tt = "multiclass_classification"
    allowed = {t.template_id for t in list_templates(paradigm=paradigm, task_type=tt)}
    out: list[str] = []
    seen: set[str] = set()
    for tid in template_ids:
        tid = str(tid).strip()
        if not tid or tid in seen:
            continue
        if tid not in allowed:
            continue
        seen.add(tid)
        out.append(tid)
    return out


def build_baseline_entries(
    project_id: str,
    task_spec: dict[str, Any],
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """Manifest baselines list: type zoo + optional ml."""
    strategy = manifest.get("baseline_strategy")
    if not isinstance(strategy, dict):
        strategy = default_baseline_strategy(project_id, task_spec, manifest=manifest)
    entries: list[dict[str, Any]] = []
    if _ml_enabled(project_id, task_spec, manifest, strategy):
        ml = strategy.get("ml") or {}
        entries.append(
            {
                "name": "xgboost_baseline",
                "type": "ml",
                "runner": str(ml.get("runner") or "train_xgboost"),
                "config": dict(ml.get("config") or {"max_depth": 4, "n_estimators": 20}),
            }
        )
    nn = strategy.get("nn") if isinstance(strategy.get("nn"), dict) else {}
    template_ids = list(nn.get("template_ids") or [])
    if not template_ids:
        template_ids = [_resolve_nn_template_id(task_spec, {**manifest, "baseline_strategy": strategy})]
    template_ids = _filter_template_ids(task_spec, template_ids)
    if not template_ids:
        template_ids = [resolve_template_id(task_spec)]
    max_nn = int(nn.get("count") or len(template_ids) or 1)
    for tid in template_ids[: max(1, max_nn)]:
        entries.append(
            {
                "name": f"zoo_{tid}",
                "type": "zoo",
                "template_id": tid,
                "use_catalog_default": bool(nn.get("use_catalog_default", True)),
                "mutations": [],
            }
        )
    return entries


def merge_baseline_strategy_into_manifest(
    manifest: dict[str, Any],
    project_id: str,
    task_spec: dict[str, Any],
) -> dict[str, Any]:
    out = dict(manifest)
    if not isinstance(out.get("baseline_strategy"), dict):
        out["baseline_strategy"] = default_baseline_strategy(project_id, task_spec, manifest=out)
    return out

# AI Generated End
