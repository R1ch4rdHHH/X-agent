# AI Generated Start
"""M2: Initial Search Manifest (ADR-009, ADR-010)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import pandas as pd
import yaml

from xagent.shared.llm_coding.recipes_synth import RECIPE_MANIFEST_LLM
from xagent.shared.llm_coding.service import get_llm_coding_service
from xagent.shared.llm_coding.types import SynthContext
from xagent.shared.paths import project_dir


def _default_mlp_dsl(input_dim: int, output_dim: int = 1) -> dict[str, Any]:
    return {
        "name": "simple_mlp",
        "nodes": [
            {"id": "input", "params": {"type": "Linear", "params": {"in_features": input_dim, "out_features": 64}}},
            {"id": "bn1", "params": {"type": "BatchNorm1d", "params": {"num_features": 64}}},
            {"id": "relu1", "params": {"type": "ReLU", "params": {}}},
            {
                "id": "out",
                "params": {
                    "type": "Linear",
                    "params": {"in_features": 64, "out_features": int(max(1, output_dim))},
                },
            },
        ],
        "edges": [["input", "bn1"], ["bn1", "relu1"], ["relu1", "out"]],
        "skip_connections": [],
        "submodules": {},
    }


# AI Generated Start
ML_RUNNERS_AVAILABLE: list[str] = ["train_xgboost"]

MANIFEST_SYSTEM_PROMPT = """你是 X-Agent 的 M2 元分析模块。只输出一个 JSON 对象（initial_search_manifest），不要 Markdown、不要解释文字。
注意：不要输出 baselines 字段；基线计划由独立模块生成。

## 顶层字段（全部必填）
- task_summary: string
- modeling_bias: string，取值建议 tree_friendly | nn_friendly | hybrid
- nn_input_schema: object（见下）
- search_space_suggestions: object
- risks: array of string

## nn_input_schema（必填字段）
- input_dim: int，送入 NN 的数值特征维度（须与 NN 基线 DSL 入口 Linear.in_features 一致）
- feature_columns: string[]
- encoding_notes: string
- input_dim_rationale: string

## 禁止的输出模式
- 输出 baselines 数组（基线由后续独立步骤生成）
- 使用 model_name / expected_performance 代替结构化字段

业务偏好请写在 task_summary、modeling_bias、risks 中。"""


def _example_baselines(input_dim: int, output_dim: int = 1) -> list[dict[str, Any]]:
    dsl = _default_mlp_dsl(input_dim, output_dim=output_dim)
    return [
        {
            "name": "xgboost_baseline",
            "type": "ml",
            "runner": "train_xgboost",
            "config": {"max_depth": 4, "n_estimators": 20},
        },
        {"name": "simple_mlp", "type": "nn", "dsl": dsl},
    ]


def _architecture_dsl_contract() -> dict[str, Any]:
    return {
        "description": "ArchitectureDSL for type=nn baselines only",
        "required_top_level": ["name", "nodes", "edges", "skip_connections", "submodules"],
        "node_shape": {
            "id": "unique string",
            "params": {"type": "LayerClassName", "params": "layer constructor kwargs"},
        },
        "allowed_layer_types_tabular": [
            "Linear",
            "BatchNorm1d",
            "ReLU",
            "Dropout",
            "Flatten",
        ],
        "rules": [
            "edges reference existing node ids; DAG without cycles",
            "exactly one entry Linear with in_features = nn_input_schema.input_dim",
            "final Linear out_features must match task_type (binary/regression=1, multiclass>=2)",
            "do not use placeholder in_features: auto",
        ],
    }


def _manifest_output_contract() -> dict[str, Any]:
    return {
        "baselines_min_count": 2,
        "baselines_must_include_types": ["ml", "nn"],
        "ml_runners_available": ML_RUNNERS_AVAILABLE,
        "ml_baseline_required_fields": ["name", "type", "runner", "config"],
        "nn_baseline_required_fields": ["name", "type", "dsl"],
        "forbidden_baseline_fields": [
            "model_name",
            "expected_performance",
            "rationale-only entries without type",
        ],
        "ml_execution": "M7 runner_type=ml -> M8 src/runners/{runner}.py (no code_bundle, no dsl)",
        "nn_execution": "M3 -> M4 compile dsl -> code_bundle/train.py -> M8",
    }


def build_manifest_llm_messages(
    task_spec: dict[str, Any],
    data_sample: pd.DataFrame,
    *,
    diagnostic: dict[str, Any],
    input_dim: int,
    output_dim: int = 1,
) -> list[dict[str, str]]:
    feature_cols = [
        c
        for c in data_sample.columns
        if c not in (task_spec.get("constraints", {}).get("forbidden_features") or [])
        and c != task_spec.get("data", {}).get("target_column")
    ]
    user_payload = {
        "task_spec": task_spec,
        "sample_rows": data_sample.head(5).to_dict(orient="records"),
        "diagnostic": diagnostic,
        "inferred_input_dim_hint": input_dim,
        "feature_columns_hint": feature_cols,
        "output_contract": _manifest_output_contract(),
        "architecture_dsl_contract": _architecture_dsl_contract(),
        "example_baselines": _example_baselines(input_dim, output_dim=output_dim),
        "example_nn_input_schema": {
            "input_dim": input_dim,
            "feature_columns": feature_cols,
            "encoding_notes": "numeric columns only unless diagnostic suggests otherwise",
            "input_dim_rationale": "count of numeric feature columns after removing target and forbidden_features",
        },
    }
    return [
        {"role": "system", "content": MANIFEST_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]
# AI Generated End


def is_executable_baseline(entry: Any) -> bool:
    from xagent.m2_meta.baselines import is_executable_baseline as _is_exec

    return _is_exec(entry)


def default_baselines(
    input_dim: int,
    nn_dsl: dict[str, Any] | None = None,
    *,
    output_dim: int = 1,
    project_id: str | None = None,
    task_spec: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Zoo NN + optional ML — same strategy as ensure_baselines_for_project."""
    from xagent.m2_meta.baselines import default_baselines as _zoo_default_baselines

    return _zoo_default_baselines(
        input_dim,
        nn_dsl,
        output_dim=output_dim,
        project_id=project_id,
        task_spec=task_spec,
    )


def _manifest_input_dim(manifest: dict[str, Any]) -> int:
    schema = manifest.get("nn_input_schema")
    if isinstance(schema, dict) and schema.get("input_dim"):
        return int(schema["input_dim"])
    return 8


def normalize_manifest(
    manifest: dict[str, Any],
    *,
    input_dim: int | None = None,
    output_dim: int = 1,
) -> dict[str, Any]:
    """Normalize manifest meta only (baselines live in initial_baselines.yaml)."""
    del output_dim  # kept for call-site compatibility
    out = dict(manifest)
    out.pop("baselines", None)
    dim = input_dim if input_dim is not None else _manifest_input_dim(out)
    schema = out.get("nn_input_schema")
    if not isinstance(schema, dict):
        out["nn_input_schema"] = {"input_dim": dim}
    elif not schema.get("input_dim"):
        schema = dict(schema)
        schema["input_dim"] = dim
        out["nn_input_schema"] = schema
    return out


def _read_manifest_file(project_id: str) -> dict[str, Any] | None:
    path = project_dir(project_id) / "initial_search_manifest.yaml"
    if not path.exists():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def ensure_manifest_for_project(
    project_id: str,
    *,
    llm_fn: Callable[..., str] | None = None,
) -> dict[str, Any] | None:
    """Return manifest on disk, creating or repairing it when task_spec and data exist."""
    raw = _read_manifest_file(project_id)
    if raw:
        # AI Generated Start
        fixed = sync_manifest_to_task_spec(project_id)
        if fixed is None:
            fixed, _ = ensure_manifest_normalized(project_id)
        return fixed
        # AI Generated End

    from xagent.m1_task.task_spec import load_task_spec

    task_spec = load_task_spec(project_id)
    if not task_spec:
        return None
    sample = _sample_frame_for_project(project_id)
    if sample is None and not _allows_tensor_manifest(project_id):
        return None
    diag_path = project_dir(project_id) / "data_diagnostic.json"
    diagnostic: dict[str, Any] = {}
    if diag_path.exists():
        try:
            loaded = json.loads(diag_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                diagnostic = loaded
        except json.JSONDecodeError:
            diagnostic = {}
    manifest = analyze_problem(
        task_spec,
        sample,
        diagnostic=diagnostic,
        llm_fn=llm_fn,
        project_id=project_id,
    )
    write_manifest(project_id, manifest)
    return load_manifest(project_id)


def ensure_manifest_normalized(project_id: str) -> tuple[dict[str, Any] | None, bool]:
    """Load manifest meta, normalize on disk if needed."""
    raw = _read_manifest_file(project_id)
    if not raw:
        return None, False
    fixed = normalize_manifest(raw)
    before = yaml.safe_dump({k: v for k, v in raw.items() if k != "baselines"}, sort_keys=False)
    after = yaml.safe_dump(fixed, sort_keys=False)
    changed = before != after
    if changed:
        write_manifest(project_id, fixed)
    from xagent.m2_meta.baselines import ensure_baselines_for_project, ensure_baselines_normalized

    ensure_baselines_normalized(project_id)
    if fixed:
        try:
            ensure_baselines_for_project(project_id)
        except FileNotFoundError:
            pass
    return fixed, changed


def _infer_input_dim(task_spec: dict, diagnostic: dict, sample: pd.DataFrame | None) -> int:
    if sample is None or sample.empty:
        hint = diagnostic.get("input_dim_hint") or diagnostic.get("tensor_schema", {}).get("input_dim")
        if hint:
            return max(int(hint), 1)
        project_id = str(task_spec.get("project_id") or "")
        if project_id:
            try:
                from xagent.dataset.contract import load_contract

                schema = (load_contract(project_id) or {}).get("schema") or {}
                if schema.get("input_dim"):
                    return max(int(schema["input_dim"]), 1)
            except Exception:
                pass
    forbidden = set(task_spec.get("constraints", {}).get("forbidden_features") or [])
    target = task_spec.get("data", {}).get("target_column")
    cols = [c for c in sample.columns if c not in forbidden and c != target]
    return max(len(cols), 1)


# AI Generated Start
def _allows_tensor_manifest(project_id: str) -> bool:
    """True when project uses sharded tensor data (no CSV sample required for M2)."""
    try:
        from xagent.dataset.contract import load_contract

        kind = str((load_contract(project_id) or {}).get("kind") or "")
        if kind in ("pt_shards_mmoe", "custom"):
            return True
    except Exception:
        pass
    diag_path = project_dir(project_id) / "data_diagnostic.json"
    if diag_path.exists():
        try:
            diag = json.loads(diag_path.read_text(encoding="utf-8"))
            if isinstance(diag, dict) and diag.get("probe_type") == "tensor_shards":
                return True
        except json.JSONDecodeError:
            pass
    return False


def _sample_frame_for_project(project_id: str) -> pd.DataFrame | None:
    if _allows_tensor_manifest(project_id):
        return None
    root = project_dir(project_id)
    uploads = root / "uploads"
    data_files = sorted(uploads.glob("*.csv")) if uploads.exists() else []
    if not data_files:
        return None
    try:
        return pd.read_csv(data_files[0], nrows=200)
    except Exception:
        return None


def _sync_nn_baseline_dsl_input_dim(manifest: dict[str, Any], input_dim: int) -> dict[str, Any]:
    out = dict(manifest)
    baselines = list(out.get("baselines") or [])
    patched: list[dict[str, Any]] = []
    for b in baselines:
        if not isinstance(b, dict) or b.get("type") != "nn":
            patched.append(b)
            continue
        dsl = b.get("dsl")
        if not isinstance(dsl, dict):
            patched.append(b)
            continue
        nodes = list(dsl.get("nodes") or [])
        changed = False
        for node in nodes:
            if not isinstance(node, dict):
                continue
            params = node.get("params") if isinstance(node.get("params"), dict) else {}
            if str(params.get("type")) != "Linear":
                continue
            lp = params.get("params") if isinstance(params.get("params"), dict) else {}
            if "in_features" in lp:
                lp["in_features"] = int(input_dim)
                params["params"] = lp
                node["params"] = params
                changed = True
                break
        if changed:
            dsl = dict(dsl)
            dsl["nodes"] = nodes
            b = dict(b)
            b["dsl"] = dsl
        patched.append(b)
    out["baselines"] = patched
    return out


def _sync_nn_baseline_dsl_output_dim(manifest: dict[str, Any], output_dim: int) -> dict[str, Any]:
    out = dict(manifest)
    if output_dim <= 0:
        return out
    baselines = list(out.get("baselines") or [])
    patched: list[dict[str, Any]] = []
    for b in baselines:
        if not isinstance(b, dict) or b.get("type") != "nn":
            patched.append(b)
            continue
        dsl = b.get("dsl")
        if not isinstance(dsl, dict):
            patched.append(b)
            continue
        nodes = list(dsl.get("nodes") or [])
        changed = False
        for node in reversed(nodes):
            if not isinstance(node, dict):
                continue
            params = node.get("params") if isinstance(node.get("params"), dict) else {}
            if str(params.get("type")) != "Linear":
                continue
            lp = params.get("params") if isinstance(params.get("params"), dict) else {}
            lp["out_features"] = int(max(1, output_dim))
            params["params"] = lp
            node["params"] = params
            changed = True
            break
        if changed:
            dsl = dict(dsl)
            dsl["nodes"] = nodes
            b = dict(b)
            b["dsl"] = dsl
        patched.append(b)
    out["baselines"] = patched
    return out


def sync_manifest_to_task_spec(project_id: str, task_spec: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """
    Keep manifest input_dim aligned with latest task_spec forbidden/features.
    Prevent stale `input.dim` from crashing NN runs after review-driven spec edits.
    """
    raw = _read_manifest_file(project_id)
    if not raw:
        return None
    if task_spec is None:
        from xagent.m1_task.task_spec import load_task_spec

        task_spec = load_task_spec(project_id) or {}
    sample = _sample_frame_for_project(project_id)
    diagnostic: dict[str, Any] = {}
    diag_path = project_dir(project_id) / "data_diagnostic.json"
    if diag_path.exists():
        try:
            loaded = json.loads(diag_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                diagnostic = loaded
        except json.JSONDecodeError:
            diagnostic = {}
    inferred_dim = _infer_input_dim(task_spec or {}, diagnostic, sample)
    from xagent.shared.nn_output import infer_nn_output_dim
    from xagent.m2_meta.baselines import ensure_baselines_normalized, normalize_baselines, write_baselines
    from xagent.m2_meta.baseline_strategy import merge_baseline_strategy_into_manifest

    output_dim = infer_nn_output_dim(task_spec or {}, project_id)
    fixed = normalize_manifest(raw, input_dim=inferred_dim, output_dim=output_dim)
    fixed = merge_baseline_strategy_into_manifest(fixed, project_id, task_spec or {})
    schema = dict(fixed.get("nn_input_schema") or {})
    schema["input_dim"] = inferred_dim
    fixed["nn_input_schema"] = schema
    before = yaml.safe_dump({k: v for k, v in raw.items() if k != "baselines"}, allow_unicode=True, sort_keys=False)
    after = yaml.safe_dump(fixed, allow_unicode=True, sort_keys=False)
    if before != after:
        write_manifest(project_id, fixed)

    bl, bl_changed = ensure_baselines_normalized(project_id)
    if bl_changed or bl:
        from xagent.m1_task.task_spec import load_task_spec

        ts = load_task_spec(project_id) or task_spec or {}
        rebuilt = normalize_baselines(
            bl,
            input_dim=inferred_dim,
            output_dim=output_dim,
            project_id=project_id,
            task_spec=ts,
            manifest=fixed,
        )
        if rebuilt != bl:
            write_baselines(project_id, rebuilt)
    return fixed
# AI Generated End


def analyze_problem(
    task_spec: dict[str, Any],
    data_sample: pd.DataFrame | None,
    *,
    diagnostic: dict[str, Any] | None = None,
    llm_fn: Callable[..., str] | None = None,
    project_id: str | None = None,
) -> dict[str, Any]:
    diagnostic = diagnostic or {}
    frame = data_sample if data_sample is not None else pd.DataFrame()
    input_dim = _infer_input_dim(task_spec, diagnostic, frame if not frame.empty else None)
    from xagent.shared.nn_output import infer_nn_output_dim

    output_dim = infer_nn_output_dim(task_spec, project_id)
    messages = build_manifest_llm_messages(
        task_spec,
        frame,
        diagnostic=diagnostic,
        input_dim=input_dim,
        output_dim=output_dim,
    )
    raw: dict[str, Any] = {}
    ctx = SynthContext(
        name="manifest_llm",
        project_id=project_id,
        module="m2",
        label="manifest",
        payload={"messages": messages},
    )
    result = get_llm_coding_service().synth(RECIPE_MANIFEST_LLM, ctx, llm_fn=llm_fn)
    if result.ok and isinstance(result.data, dict):
        raw = result.data
    feature_cols = [
        c
        for c in frame.columns
        if c not in (task_spec.get("constraints", {}).get("forbidden_features") or [])
        and c != task_spec.get("data", {}).get("target_column")
    ]
    if not feature_cols and input_dim:
        feature_cols = [f"tensor_feat_{i}" for i in range(min(input_dim, 8))]
    nn_schema = raw.get("nn_input_schema")
    if not isinstance(nn_schema, dict):
        nn_schema = {
            "input_dim": input_dim,
            "feature_columns": feature_cols,
            "encoding_notes": "numeric columns only for MVP",
            "input_dim_rationale": f"{len(feature_cols)} features after forbidden/target removal",
        }
    if not nn_schema.get("input_dim"):
        nn_schema["input_dim"] = input_dim
    dim = int(nn_schema["input_dim"])
    manifest = normalize_manifest(
        {
            "task_summary": raw.get("task_summary") or "Auto manifest from task spec",
            "modeling_bias": raw.get("modeling_bias") or "hybrid",
            "nn_input_schema": nn_schema,
            "search_space_suggestions": raw.get("search_space_suggestions")
            or {
                "num_layers_range": [2, 4],
                "learning_rate_range": [1e-4, 1e-2],
                "hidden_dim_range": [32, 128],
            },
            "risks": raw.get("risks") or [],
        },
        input_dim=dim,
        output_dim=output_dim,
    )
    if project_id and _allows_tensor_manifest(project_id):
        manifest["modeling_bias"] = "nn_friendly"
    if project_id:
        from xagent.m2_meta.baseline_strategy import merge_baseline_strategy_into_manifest

        manifest = merge_baseline_strategy_into_manifest(manifest, project_id, task_spec)
    return manifest


def write_manifest(project_id: str, manifest: dict[str, Any]) -> Path:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    path = root / "initial_search_manifest.yaml"
    body = dict(manifest)
    legacy_baselines = body.pop("baselines", None)
    normalized = normalize_manifest(body)
    path.write_text(yaml.safe_dump(normalized, allow_unicode=True, sort_keys=False), encoding="utf-8")
    if legacy_baselines:
        from xagent.m2_meta.baselines import write_baselines

        bl = legacy_baselines if isinstance(legacy_baselines, list) else []
        if bl:
            write_baselines(project_id, bl)
    return path


def load_manifest(project_id: str) -> dict[str, Any] | None:
    raw = _read_manifest_file(project_id)
    if not raw:
        return None
    body = dict(raw)
    body.pop("baselines", None)
    return normalize_manifest(body)
# AI Generated End
