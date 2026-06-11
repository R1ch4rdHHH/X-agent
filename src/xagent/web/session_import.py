# AI Generated Start
"""Clone pre-manifest session config into a new Run (from Manifest step onward)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from xagent.m1_task.intent import is_intent_completed, load_business_intent
from xagent.m1_task.project import bootstrap_project_data, create_project, create_project_from_dataset
from xagent.m1_task.task_spec import load_task_spec
from xagent.m11_workflow.engine import transition
from xagent.shared.paths import project_dir
from xagent.shared.types import ProjectState
from xagent.web.sessions import append_session_log, get_session_detail, list_sessions, session_meta_path, write_session_meta

_PRE_MANIFEST_FILES = ("business_intent.json", "task_spec.yaml", "data_diagnostic.json")
_PRE_MANIFEST_DIRS = ("task_spec_versions",)


def _copy_pre_manifest_artifacts(src_root: Path, dst_root: Path) -> bool:
    """Copy intent / spec / diagnostic; never copy manifest or baselines."""
    has_task_spec = False
    for name in _PRE_MANIFEST_FILES:
        src = src_root / name
        if not src.is_file():
            continue
        shutil.copy2(src, dst_root / name)
        if name == "task_spec.yaml":
            has_task_spec = True
    for name in _PRE_MANIFEST_DIRS:
        src = src_root / name
        if src.is_dir():
            shutil.copytree(src, dst_root / name, dirs_exist_ok=True)
            has_task_spec = True
    contract_src = src_root / "dataset" / "contract.yaml"
    if contract_src.is_file():
        (dst_root / "dataset").mkdir(parents=True, exist_ok=True)
        shutil.copy2(contract_src, dst_root / "dataset" / "contract.yaml")
    return has_task_spec


def list_importable_sessions() -> list[dict[str, Any]]:
    """Runs with confirmed business intent (may already have manifest on source)."""
    data = list_sessions()
    out: list[dict[str, Any]] = []
    for bucket in ("active", "completed"):
        for row in data.get(bucket) or []:
            sid = str(row.get("session_id") or "")
            if not sid or not row.get("intent_completed"):
                continue
            meta: dict[str, Any] = {}
            mp = session_meta_path(sid)
            if mp.exists():
                try:
                    meta = json.loads(mp.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    meta = {}
            intent = load_business_intent(sid)
            out.append(
                {
                    "session_id": sid,
                    "display_name": row.get("display_name") or sid,
                    "workflow_state": row.get("workflow_state"),
                    "source": meta.get("source") or row.get("source"),
                    "dataset_path": meta.get("dataset_path") or "",
                    "model_paradigm": intent.get("model_paradigm"),
                    "business_goal": (intent.get("business_goal") or intent.get("business_goal_original") or "")[:120],
                    "task_family": intent.get("task_family"),
                    "preferred_template_id": intent.get("preferred_template_id")
                    or (intent.get("model") or {}).get("template_id"),
                    "has_task_spec": load_task_spec(sid) is not None,
                }
            )
    return out


def create_session_from_import(
    source_session_id: str,
    *,
    display_name: str | None = None,
) -> dict[str, Any]:
    """
    New project: same dataset reference + copied pre-manifest config.
    Workflow → manifest_ready when task_spec exists, else task_define.
    """
    src_root = project_dir(source_session_id)
    if not src_root.exists():
        raise ValueError(f"source session not found: {source_session_id}")
    if not is_intent_completed(source_session_id):
        raise ValueError("源 Run 尚未确认业务意图，无法导入")

    intent_path = src_root / "business_intent.json"
    if not intent_path.is_file():
        raise ValueError("源 Run 缺少 business_intent.json")

    mp = session_meta_path(source_session_id)
    meta: dict[str, Any] = {}
    if mp.exists():
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            meta = {}

    dataset_path = str(meta.get("dataset_path") or "").strip()
    if not dataset_path:
        uploads = sorted((src_root / "uploads").glob("*"))
        if uploads:
            dataset_path = str(uploads[0].resolve())
    if not dataset_path or not Path(dataset_path).expanduser().exists():
        raise ValueError("源 Run 数据集路径无效，无法复用")

    path = Path(dataset_path).expanduser().resolve()
    label = (display_name or "").strip() or f"{meta.get('display_name') or source_session_id} (导入)"
    source_kind = str(meta.get("source") or "import")

    if path.is_dir():
        new_pid = create_project_from_dataset([], str(path), display_name=label)
    else:
        new_pid = create_project([], str(path))

    dst_root = project_dir(new_pid)
    has_task_spec = _copy_pre_manifest_artifacts(src_root, dst_root)
    draft_src = src_root / "intent_draft.json"
    if draft_src.exists():
        draft_dst = dst_root / "intent_draft.json"
        if draft_dst.exists():
            try:
                draft_dst.unlink()
            except OSError:
                pass

    extra = {
        "imported_from": source_session_id,
        "create_model_paradigm": meta.get("create_model_paradigm"),
        "create_task_family": meta.get("create_task_family"),
        "create_preferred_template_id": meta.get("create_preferred_template_id"),
    }
    extra = {k: v for k, v in extra.items() if v}

    write_session_meta(
        new_pid,
        dataset_name=label,
        source=f"import_{source_kind}",
        dataset_path=str(path),
        extra=extra,
    )
    append_session_log(new_pid, f"从 Run {source_session_id} 导入配置（从 Manifest 阶段继续）")
    bootstrap_project_data(new_pid)

    if has_task_spec or load_task_spec(new_pid):
        transition(new_pid, ProjectState.MANIFEST_READY, f"imported from {source_session_id}")
        append_session_log(new_pid, "已复用 Task Spec，请生成 Manifest")
        skip_to_manifest = True
        skip_to_task_spec = False
    else:
        transition(new_pid, ProjectState.TASK_DEFINE, f"imported from {source_session_id}")
        append_session_log(new_pid, "已复用业务意图，请生成 Task Spec")
        skip_to_manifest = False
        skip_to_task_spec = True

    detail = get_session_detail(new_pid)
    if detail:
        detail["imported_from"] = source_session_id
        detail["skip_to_manifest"] = skip_to_manifest
        detail["skip_to_task_spec"] = skip_to_task_spec
    return detail or {
        "session_id": new_pid,
        "project_id": new_pid,
        "imported_from": source_session_id,
        "skip_to_manifest": skip_to_manifest,
        "skip_to_task_spec": skip_to_task_spec,
    }

# AI Generated End
