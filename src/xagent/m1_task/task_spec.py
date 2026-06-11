# AI Generated Start
"""M1c: infer and persist task_spec.yaml."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from xagent.shared.llm_client import _llm_settings
from xagent.shared.llm_coding.recipes_synth import RECIPE_TASK_SPEC_LLM
from xagent.shared.llm_coding.service import get_llm_coding_service
from xagent.shared.llm_coding.types import SynthContext
from xagent.shared.paths import project_dir
from xagent.shared.feature_pipeline.schema import normalize_feature_pipeline
from xagent.shared.metrics_eval import is_executable_cost_definition
from xagent.shared.training_loss import normalize_training_loss

_VALID_TASK = frozenset({"binary_classification", "multiclass", "regression"})


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_cost(fp: float = 5, fn: float = 2000) -> str:
    return (
        f"fp_cost = {int(fp)}\nfn_cost = {int(fn)}\n"
        "fp = ((y_true == 0) & (y_pred == 1)).sum()\n"
        "fn = ((y_true == 1) & (y_pred == 0)).sum()\n"
        "fp * fp_cost + fn * fn_cost"
    )


def _default_cost_for_task(task_type: str, fp: float, fn: float) -> str:
    if task_type == "multiclass":
        return (
            "def cost_function(y_true, y_pred):\n"
            "    import numpy as np\n"
            "    return float(np.sum(np.asarray(y_true).ravel() != np.asarray(y_pred).ravel()))"
        )
    if task_type == "regression":
        return "mse = float(np.mean((np.asarray(y_true).ravel() - np.asarray(y_pred).ravel()) ** 2))\nmse"
    return _default_cost(fp, fn)


def normalize_cost_function_definition(
    task_type: str,
    raw: Any,
    *,
    fp_cost: float = 5.0,
    fn_cost: float = 2000.0,
) -> tuple[str, str | None]:
    """
    Return (executable_python, optional_note).
    LLM sometimes puts Chinese prose in cost_function_definition; keep as note and substitute code.
    """
    text = str(raw or "").strip()
    note: str | None = None
    if text and not is_executable_cost_definition(text):
        note = text
        text = ""
    if not text:
        text = _default_cost_for_task(task_type, fp_cost, fn_cost)
    return text, note


def _forbidden(diagnostic: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for r in diagnostic.get("leakage_risks") or []:
        if r.get("severity") in ("high", "medium") and r.get("column"):
            out.append(str(r["column"]))
    return sorted(set(out))


def _build_spec_from_llm(
    business_intent: dict[str, Any],
    diagnostic: dict[str, Any],
    project_id: str,
    dataset_rel: str,
    llm_fn: Callable[..., str] | None = None,
) -> dict[str, Any]:
    from xagent.m1_task.intent import infer_task_type

    target = (
        business_intent.get("suggested_target_column")
        or diagnostic.get("suggested_target")
        or "target"
    )
    forbidden = _forbidden(diagnostic)
    cm = business_intent.get("cost_matrix") or {}
    fp = (cm.get("false_positive") or {}).get("cost", 5)
    fn = (cm.get("false_negative") or {}).get("cost", 2000)
    task_family = str(business_intent.get("task_family") or "classification")
    model_paradigm = str(
        business_intent.get("modeling_paradigm")
        or business_intent.get("model_paradigm")
        or "discriminative"
    )
    is_causal = model_paradigm == "causal"
    prompt = {
        "business_intent": business_intent,
        "model_paradigm": model_paradigm,
        "task_family": task_family,
        "diagnostic_summary": {
            "row_count": diagnostic.get("row_count"),
            "suggested_target": target,
            "leakage_risks": diagnostic.get("leakage_risks"),
            "target_imbalance_ratio": diagnostic.get("target_imbalance_ratio"),
        },
        "required_fields": [
            "task_type",
            "target_column",
            "positive_label",
            "primary_metric",
            "cost_function_definition",
            "training_loss",
            "feature_pipeline",
            "constraints",
        ],
        "training_loss_guide": {
            "binary_classification": "kind: bce|focal; pos_weight: auto|number",
            "multiclass": "kind: cross_entropy|focal; class_weight: auto|list",
            "regression": "kind: mse",
            "auto_weights": "use auto to derive from cost_matrix (fn/fp ratio or inverse frequency)",
        },
    }
    messages = [
        {
            "role": "system",
            "content": (
                "You output JSON only for a modeling Task Spec. "
                "Include primary_metric (accuracy|f1_macro|f1_micro|custom_cost|mse|...), "
                "cost_function_definition as EXECUTABLE Python ONLY (def cost_function(...) or expressions with y_true,y_pred,np), "
                "NEVER put Chinese prose in cost_function_definition; put explanations in cost_function_note. "
                "Include training_loss (declarative: kind + pos_weight/class_weight). "
                "Include feature_pipeline with ordered ops: encode_categorical, binning, interaction, scale. "
                "Never use bce for multiclass; never use cross_entropy for binary."
            ),
        },
        {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
    ]
    raw: dict[str, Any] = {}
    ctx = SynthContext(
        name="task_spec_llm",
        project_id=project_id,
        module="m1",
        label="task_spec",
        payload={"messages": messages},
    )
    if llm_fn is not None or _llm_settings().get("api_key"):
        result = get_llm_coding_service().synth(RECIPE_TASK_SPEC_LLM, ctx, llm_fn=llm_fn)
        if result.ok and isinstance(result.data, dict):
            raw = result.data
    llm_task_type = raw.get("task_type")
    task_type = infer_task_type(
        task_family,
        diagnostic,
        llm_task_type=str(llm_task_type) if llm_task_type else None,
    )
    if task_type not in _VALID_TASK:
        task_type = "binary_classification"
    pos_label = business_intent.get("suggested_positive_label")
    if pos_label is None:
        pos_label = raw.get("positive_label", 1)
    spec = {
        "version": 1,
        "project_id": project_id,
        "model_paradigm": model_paradigm,
        "task_family": task_family,
        "task_type": task_type,
        "data": {
            "dataset_path": dataset_rel,
            "target_column": raw.get("target_column")
            or business_intent.get("suggested_target_column")
            or target,
            "positive_label": pos_label,
            "feature_columns": None,
        },
        "primary_metric": raw.get("primary_metric")
        or ("qini" if is_causal else "custom_cost"),
        "training_loss": normalize_training_loss(
            task_type,
            raw.get("training_loss"),
            fp_cost=float(fp),
            fn_cost=float(fn),
        ),
        "train_test_split_strategy": raw.get("train_test_split_strategy") or "random",
        "evaluation_protocol": raw.get("evaluation_protocol") or "holdout",
        "test_size": float(raw.get("test_size", 0.2)),
        "random_seed": int(raw.get("random_seed", 42)),
        "time_column": raw.get("time_column"),
        "constraints": {
            "max_training_minutes": 60,
            "max_model_params": 5_000_000,
            "forbidden_features": raw.get("constraints", {}).get("forbidden_features")
            if isinstance(raw.get("constraints"), dict)
            else forbidden,
            "max_false_positive_rate": None,
            "explainability": "medium",
        },
        "resources": {"gpu_required": True, "batch_size_suggestion": 256},
        "cost_matrix": business_intent.get("cost_matrix") or cm,
        "business_ref": {
            "business_goal": business_intent.get("business_goal", ""),
            "cost_matrix_ref": "business_intent.json",
        },
        "created_at": _utc_iso(),
        "source": "m1c",
    }
    if is_causal:
        spec["modeling_paradigm"] = "causal"
        spec.setdefault("evaluation", {})
        if not isinstance(spec["evaluation"], dict):
            spec["evaluation"] = {}
        spec["evaluation"].setdefault("uplift", True)
        spec["evaluation"].setdefault("metric", "qini")
        pref = str(business_intent.get("preferred_template_id") or "").strip()
        if pref:
            spec["model"] = {**(spec.get("model") or {}), "template_id": pref}
    if not spec["constraints"]["forbidden_features"]:
        spec["constraints"]["forbidden_features"] = forbidden
    cost_def, cost_note = normalize_cost_function_definition(
        task_type,
        raw.get("cost_function_definition"),
        fp_cost=float(fp),
        fn_cost=float(fn),
    )
    spec["cost_function_definition"] = cost_def
    note = raw.get("cost_function_note") or cost_note
    if note:
        spec["cost_function_note"] = str(note)
    spec["feature_pipeline"] = normalize_feature_pipeline(
        raw.get("feature_pipeline"),
        diagnostic=diagnostic,
    )
    return spec


# AI Generated Start
def normalize_task_spec_zoo_fields(spec: dict[str, Any]) -> dict[str, Any]:
    """Align task_spec with Model Zoo (paradigm, template_id, causal columns)."""
    from xagent.models.template_resolve import architecture_to_template_id

    out = dict(spec)
    paradigm = str(out.get("modeling_paradigm") or out.get("model_paradigm") or "discriminative")
    out["modeling_paradigm"] = paradigm
    out["model_paradigm"] = paradigm
    model = dict(out.get("model") or {})
    manual_tid = (model.get("template_id") or out.get("template_id") or "").strip()
    arch = (model.get("architecture") or "").strip()
    if manual_tid:
        model["template_id"] = manual_tid
    elif arch:
        tid = architecture_to_template_id(arch)
        if tid:
            model["template_id"] = tid
    out["model"] = model
    causal = dict(out.get("causal") or {})
    data = out.get("data") or {}
    if paradigm == "causal":
        causal.setdefault("treatment_column", causal.get("treatment_column") or "treatment")
        causal.setdefault(
            "outcome_column",
            causal.get("outcome_column") or data.get("target_column") or "target",
        )
    out["causal"] = causal
    return out


# AI Generated End


def write_task_spec(project_id: str, spec: dict[str, Any]) -> Path:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    spec = normalize_task_spec_zoo_fields(spec)
    path = root / "task_spec.yaml"
    path.write_text(yaml.safe_dump(spec, allow_unicode=True, sort_keys=False), encoding="utf-8")
    ver_dir = root / "task_spec_versions"
    ver_dir.mkdir(parents=True, exist_ok=True)
    v = int(spec.get("version", 1))
    (ver_dir / f"v{v:03d}.yaml").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return path


def load_task_spec(project_id: str) -> dict[str, Any] | None:
    path = project_dir(project_id) / "task_spec.yaml"
    if not path.exists():
        return None
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return None
    return normalize_task_spec_zoo_fields(raw)


def infer_task_spec(
    business_intent: dict[str, Any],
    diagnostic: dict[str, Any],
    *,
    project_id: str,
    dataset_rel: str,
    llm_fn: Callable[..., str] | None = None,
) -> dict[str, Any]:
    return _build_spec_from_llm(business_intent, diagnostic, project_id, dataset_rel, llm_fn)


def _deep_merge(base: dict[str, Any], delta: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in delta.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def revise_task_spec(
    project_id: str,
    spec_delta: dict[str, Any],
    *,
    source: str = "m5b",
) -> dict[str, Any]:
    spec = load_task_spec(project_id) or {"project_id": project_id, "version": 0}
    merged = _deep_merge(spec, spec_delta)
    if "training_loss" in spec_delta or "task_type" in spec_delta:
        cm = merged.get("cost_matrix") or {}
        fp = float((cm.get("false_positive") or {}).get("cost", 5))
        fn = float((cm.get("false_negative") or {}).get("cost", 2000))
        merged["training_loss"] = normalize_training_loss(
            str(merged.get("task_type") or "binary_classification"),
            merged.get("training_loss"),
            fp_cost=fp,
            fn_cost=fn,
        )
    merged["version"] = int(spec.get("version", 1)) + 1
    merged["source"] = source
    merged["revised_at"] = _utc_iso()
    write_task_spec(project_id, merged)
    return merged
# AI Generated End

