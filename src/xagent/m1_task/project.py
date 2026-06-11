# AI Generated Start
"""M1: create_project, bootstrap data, generate_task_spec."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

from xagent.m1_task.intent import is_intent_completed
from xagent.m1_task.probe import load_diagnostic, run_data_probe
from xagent.m1_task.task_spec import infer_task_spec, load_task_spec, write_task_spec
from xagent.m11_workflow.engine import get_project_state, transition
from xagent.shared.paths import ensure_project_dirs, project_dir
from xagent.shared.types import ProjectState


def _normalize_intent(raw: dict[str, Any]) -> dict[str, Any]:
    """Legacy: parse intent from chat JSON (optional)."""
    from xagent.m1_task.intent import MODEL_PARADIGMS, TASK_FAMILIES

    out: dict[str, Any] = {
        "business_goal": "Predict outcome from uploaded dataset",
        "cost_matrix": {
            "false_positive": {"description": "false alarm", "cost": 5},
            "false_negative": {"description": "missed case", "cost": 2000},
        },
        "deployment": "batch",
        "constraints": [],
        "intent_completed": False,
    }
    out.update({k: v for k, v in raw.items() if v is not None})
    if isinstance(raw.get("cost_matrix"), dict):
        out["cost_matrix"].update(raw["cost_matrix"])
    if out.get("model_paradigm") not in MODEL_PARADIGMS:
        out.pop("model_paradigm", None)
    if out.get("task_family") not in TASK_FAMILIES:
        out.pop("task_family", None)
    return out


def _intent_from_chat(history: list[dict[str, Any]]) -> dict[str, Any]:
    intent: dict[str, Any] = {
        "business_goal": "Predict outcome from uploaded dataset",
        "cost_matrix": {
            "false_positive": {"description": "false alarm", "cost": 5},
            "false_negative": {"description": "missed case", "cost": 2000},
        },
        "deployment": "batch",
        "constraints": [],
        "intent_completed": False,
    }
    parts = [m.get("content", "") for m in history or [] if m.get("content")]
    if not parts:
        return intent
    blob = "\n".join(str(p) for p in parts)
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", blob)
    if fenced:
        try:
            return _normalize_intent(json.loads(fenced.group(1)))
        except json.JSONDecodeError:
            pass
    return intent


def load_business_intent(project_id: str) -> dict[str, Any]:
    from xagent.m1_task.intent import load_business_intent as _load

    return _load(project_id)


def create_project(conversation_history: list[dict[str, Any]], dataset_path: str) -> str:
    """Create project with dataset only; intent + task_spec come later."""
    src = Path(dataset_path).expanduser().resolve()
    if src.is_dir():
        return create_project_from_dataset(conversation_history, str(src))
    project_id = f"proj_{uuid.uuid4().hex[:12]}"
    root = ensure_project_dirs(project_id)
    if not src.is_file():
        raise FileNotFoundError(dataset_path)
    ext = src.suffix or ".csv"
    dest = root / "uploads" / f"raw{ext}"
    shutil.copy2(src, dest)
    from xagent.dataset.registry import register_dataset_path

    register_dataset_path(project_id, str(dest), display_name=src.name, reference_only=True)
    chat_intent = _intent_from_chat(conversation_history)
    if conversation_history and chat_intent.get("model_paradigm") and chat_intent.get("task_family"):
        from xagent.m1_task.intent import save_intent_draft

        save_intent_draft(project_id, chat_intent)
    return project_id


def create_project_from_dataset(
    conversation_history: list[dict[str, Any]],
    dataset_path: str,
    *,
    display_name: str = "",
) -> str:
    """Register a dataset directory (or file) without copying large trees."""
    from xagent.dataset.contract import ensure_contract
    from xagent.dataset.registry import register_dataset_path

    project_id = f"proj_{uuid.uuid4().hex[:12]}"
    ensure_project_dirs(project_id)
    register_dataset_path(
        project_id,
        dataset_path,
        display_name=display_name,
        reference_only=True,
    )
    ensure_contract(project_id)
    chat_intent = _intent_from_chat(conversation_history)
    if conversation_history and chat_intent.get("model_paradigm") and chat_intent.get("task_family"):
        from xagent.m1_task.intent import save_intent_draft

        save_intent_draft(project_id, chat_intent)
    return project_id


def bootstrap_project_data(project_id: str) -> dict[str, Any]:
    """M1b probe + workflow awaiting_intent (no Task Spec yet)."""
    if not project_dir(project_id).exists():
        raise FileNotFoundError(project_id)
    diagnostic = load_diagnostic(project_id)
    if diagnostic is None:
        from xagent.dataset.contract import load_contract
        from xagent.m1_task.probe import run_tensor_probe

        contract = load_contract(project_id)
        kind = str((contract or {}).get("kind") or "")
        if kind == "pt_shards_mmoe":
            diagnostic = run_tensor_probe(project_id)
        else:
            try:
                diagnostic = run_data_probe(project_id, _dataset_file(project_id))
            except FileNotFoundError:
                from xagent.dataset.profile.scan import load_layout

                layout = load_layout(project_id)
                if layout and layout.get("detected_kind") == "pt_shards_mmoe":
                    diagnostic = run_tensor_probe(project_id)
                else:
                    raise
    from xagent.dataset.contract import ensure_contract

    ensure_contract(project_id)
    state = get_project_state(project_id)
    if state == ProjectState.INIT:
        transition(project_id, ProjectState.AWAITING_INTENT, "data ready, awaiting business intent")
    return diagnostic


def _dataset_file(project_id: str) -> Path:
    uploads = project_dir(project_id) / "uploads"
    files = sorted(uploads.glob("*")) if uploads.exists() else []
    if not files:
        raise FileNotFoundError(f"No dataset under uploads/ for {project_id}")
    return files[0]


def generate_task_spec(project_id: str) -> dict[str, Any]:
    if not project_dir(project_id).exists():
        raise FileNotFoundError(project_id)
    if not is_intent_completed(project_id):
        raise ValueError("请先完成业务意图确认后再生成 Task Spec")
    existing = load_task_spec(project_id)
    if existing:
        state = get_project_state(project_id)
        if state in (ProjectState.AWAITING_INTENT, ProjectState.TASK_DEFINE):
            transition(project_id, ProjectState.MANIFEST_READY, "task spec already present")
        return existing
    diagnostic = load_diagnostic(project_id)
    if diagnostic is None:
        from xagent.dataset.contract import load_contract

        contract = load_contract(project_id)
        if str((contract or {}).get("kind") or "") == "pt_shards_mmoe":
            from xagent.m1_task.probe import run_tensor_probe

            diagnostic = run_tensor_probe(project_id)
        else:
            diagnostic = run_data_probe(project_id, _dataset_file(project_id))
    intent = load_business_intent(project_id)
    from xagent.dataset.contract import load_contract

    contract = load_contract(project_id)
    if contract and str(contract.get("kind")) in ("pt_shards_mmoe", "custom"):
        rel = "dataset/contract.yaml"
    else:
        rel = f"uploads/{_dataset_file(project_id).name}"
    spec = infer_task_spec(intent, diagnostic, project_id=project_id, dataset_rel=rel)
    if contract:
        spec.setdefault("data", {})["dataset_ref"] = "dataset/contract.yaml"
        spec["data"]["data_modality"] = (
            contract.get("schema", {}).get("data_modality")
            or ("sharded_tensor" if contract.get("kind") == "pt_shards_mmoe" else "tabular")
        )
    write_task_spec(project_id, spec)
    if get_project_state(project_id) in (ProjectState.AWAITING_INTENT, ProjectState.INIT):
        transition(project_id, ProjectState.TASK_DEFINE, "task spec generated")
    return spec
# AI Generated End
