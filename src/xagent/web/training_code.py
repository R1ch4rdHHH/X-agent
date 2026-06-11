# AI Generated Start
"""Resolve training code artifacts for an experiment run (API + UI)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.m4_codegen.model_structure import (
    DSL_FILE,
    STRUCTURE_FILE,
    read_model_structure,
)
from xagent.m8_sandbox.code_snapshot import resolve_code_root, weights_present
from xagent.m8_sandbox.checkpoint_retention import (
    keep_model_weights_top_n,
    top_experiment_ids_by_score,
)
from xagent.shared.config import project_root
from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore


def _parse_params(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    return {}


def _read_text(path: Path, *, limit: int = 120_000) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) > limit:
        return text[:limit] + f"\n\n…（已截断，共 {len(text)} 字符）"
    return text


def get_model_py_text(project_id: str, experiment_id: str) -> str:
    art = artifact_dir(project_id, experiment_id)
    # AI Generated Start
    # Model code is usually stored in artifacts/<eid>/code_snapshot/model.py (preferred).
    # Keep API resilient for older artifacts that wrote model.py at artifact root.
    root = resolve_code_root(art)
    if root and (root / "model.py").is_file():
        return _read_text(root / "model.py")
    return _read_text(art / "model.py")
    # AI Generated End


def get_experiment_code_diff(
    project_id: str,
    experiment_id: str,
    *,
    compare_to: str | None = None,
) -> dict[str, Any]:
    """Return model.py texts for side-by-side diff (frontend or API)."""
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        raise LookupError(experiment_id)
    right_id = str(experiment_id)
    if compare_to:
        left_id = str(compare_to)
    else:
        best = store.get_best_experiment(project_id)
        left_id = str(best.get("experiment_id", "")) if best else ""
        if left_id == right_id:
            parents = df[df["experiment_id"].astype(str) != right_id]
            if not parents.empty:
                left_id = str(parents.iloc[-1].get("experiment_id", ""))
            else:
                left_id = ""
    left_text = get_model_py_text(project_id, left_id) if left_id else ""
    right_text = get_model_py_text(project_id, right_id)
    return {
        "project_id": project_id,
        "left_experiment_id": left_id or None,
        "right_experiment_id": right_id,
        "left_label": left_id or "（无对比）",
        "right_label": right_id,
        "left": left_text or "（无 model.py）",
        "right": right_text or "（无 model.py）",
    }


def get_training_code_payload(project_id: str, experiment_id: str) -> dict[str, Any]:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        raise LookupError(experiment_id)
    row_df = df[df["experiment_id"].astype(str) == str(experiment_id)]
    if row_df.empty:
        raise LookupError(experiment_id)
    row = row_df.iloc[0]
    params = _parse_params(row.get("params_json"))
    runner_type = str(row.get("runner_type") or "nn")
    art = artifact_dir(project_id, experiment_id)

    # AI Generated Start
    code_root = resolve_code_root(art)
    # AI Generated End
    live_bundle_path = params.get("code_bundle_path") or ""
    if code_root is None and live_bundle_path:
        live = Path(live_bundle_path)
        if live.is_dir():
            code_root = live
    # AI Generated Start
    if code_root is None and not art.exists():
        raise LookupError(experiment_id)
    # AI Generated End

    ml_runner = params.get("ml_runner") or "train_xgboost"
    files: dict[str, str] = {}
    if code_root and code_root.is_dir():
        for name in (
            "model.py",
            "train.py",
            "runner.py",
            DSL_FILE,
            STRUCTURE_FILE,
            "training_hyperparams.json",
            "ml_config.json",
        ):
            text = _read_text(code_root / name)
            if text:
                files[name] = text

    runner_script_path = ""
    if runner_type == "ml":
        script = project_root() / "src" / "xagent" / "runners" / f"{ml_runner}.py"
        runner_script_path = str(script.resolve()) if script.exists() else ""
        if script.exists() and "runner.py" not in files:
            files["runner.py"] = _read_text(script)

    structure = ""
    art_structure = art / STRUCTURE_FILE
    if art_structure.is_file():
        structure = _read_text(art_structure)
    elif code_root and code_root.is_dir():
        structure = read_model_structure(code_root)
    elif runner_type == "ml" and files.get("runner.py"):
        structure = (
            "=" * 60 + "\n"
            f"ML 基线 · {ml_runner}\n"
            "=" * 60 + "\n"
            f"runner_script: {runner_script_path}\n"
        )

    dsl_yaml = str(row.get("dsl_yaml") or "")
    art_dsl = art / "dsl.yaml"
    if not dsl_yaml.strip() and art_dsl.is_file():
        dsl_yaml = _read_text(art_dsl)
    if not dsl_yaml.strip() and code_root and (code_root / DSL_FILE).exists():
        dsl_yaml = _read_text(code_root / DSL_FILE)

    top_n = keep_model_weights_top_n(project_id)
    keep_ids = top_experiment_ids_by_score(project_id, top_n)
    has_weights = weights_present(art)

    return {
        "project_id": project_id,
        "experiment_id": experiment_id,
        "runner_type": runner_type,
        "code_bundle_path": str(code_root.resolve()) if code_root and code_root.is_dir() else live_bundle_path,
        "code_snapshot": str((art / "code_snapshot").resolve())
        if (art / "code_snapshot").is_dir()
        else None,
        "ml_runner": ml_runner if runner_type == "ml" else None,
        "runner_script_path": runner_script_path or None,
        "model_structure": structure,
        "dsl_yaml": dsl_yaml,
        "files": files,
        "weights_retained": has_weights,
        "in_topn_weights": experiment_id in keep_ids,
        "keep_model_weights_top_n": top_n,
    }
# AI Generated End
