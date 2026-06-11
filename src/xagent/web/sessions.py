# AI Generated Start
"""List and summarize isolated experiment sessions (projects)."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.m1_task.intent import is_intent_completed, load_intent_draft
from xagent.m1_task.task_spec import load_task_spec
from xagent.m11_workflow.engine import get_project_state
from xagent.shared.config import get_data_lake_path
from xagent.shared.paths import project_dir
from xagent.shared.types import ProjectState
from xagent.web.progress import get_project_progress

_COMPLETED_STATES = frozenset(
    {ProjectState.COMPLETED.value, ProjectState.PAUSED.value}
)


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def session_meta_path(project_id: str) -> Path:
    return project_dir(project_id) / "session_meta.json"


def write_session_meta(
    project_id: str,
    *,
    dataset_name: str = "",
    source: str = "upload",
    dataset_path: str = "",
    extra: dict[str, Any] | None = None,
) -> None:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    path = session_meta_path(project_id)
    existing: dict[str, Any] = {}
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    meta = {
        "session_id": project_id,
        "display_name": existing.get("display_name") or dataset_name or project_id,
        "dataset_name": dataset_name,
        "source": source,
        "dataset_path": dataset_path,
        "created_at": existing.get("created_at") or _utc_iso(),
        "updated_at": _utc_iso(),
    }
    if extra:
        meta.update(extra)
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")


def append_session_log(project_id: str, message: str) -> None:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    log_path = root / "activity.log"
    line = f"[{_utc_iso()}] {message}\n"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(line)


def read_session_log(project_id: str, tail_lines: int = 200) -> str:
    log_path = project_dir(project_id) / "activity.log"
    if not log_path.exists():
        return ""
    lines = log_path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[-tail_lines:])


def _activity_log_for_detail(project_id: str, *, tail_lines: int = 350) -> str:
    try:
        from xagent.web.project_logs import build_unified_session_log

        return build_unified_session_log(project_id, tail_lines=tail_lines)
    except Exception:
        return read_session_log(project_id, tail_lines=tail_lines)


def _session_summary(
    project_id: str,
    *,
    require_meta: bool = False,
) -> dict[str, Any] | None:
    root = project_dir(project_id)
    if not root.exists():
        return None
    mp = session_meta_path(project_id)
    if require_meta and not mp.exists():
        return None
    meta: dict[str, Any] = {}
    if mp.exists():
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            meta = {}
    wf = get_project_state(project_id).value
    category = "completed" if wf in _COMPLETED_STATES else "active"
    progress = get_project_progress(project_id)
    from xagent.m6_loop.search_rounds import last_round

    lr = last_round(project_id)
    last_round_brief = (lr or {}).get("proposal_brief") or (lr or {}).get("round_summary") or ""
    spec = load_task_spec(project_id)
    uploads = root / "uploads"
    data_file = ""
    if uploads.exists():
        files = sorted(uploads.glob("*"))
        if files:
            data_file = files[0].name
    return {
        "session_id": project_id,
        "display_name": meta.get("display_name") or data_file or project_id,
        "category": category,
        "workflow_state": wf,
        "created_at": meta.get("created_at"),
        "updated_at": meta.get("updated_at"),
        "dataset_name": meta.get("dataset_name") or data_file,
        "source": meta.get("source") or "",
        "has_task_spec": spec is not None,
        "intent_completed": is_intent_completed(project_id),
        "intent_required": wf in ("init", "awaiting_intent", "task_define") and not is_intent_completed(project_id),
        "has_intent_draft": load_intent_draft(project_id) is not None,
        "budget_used": progress["search"]["budget_used"],
        "budget_total": progress["search"]["budget_total"],
        "best_primary_score": progress["search"].get("best_primary_score"),
        "experiments_total": progress["experiments"]["total"],
        "experiments_active": progress["experiments"]["active"],
        "checklist": progress["checklist"],
        "current_task": progress.get("current_task"),
        "pending_task": progress.get("pending_task"),
        "last_round_brief": last_round_brief or None,
        "baselines": progress.get("baselines"),
        "baseline_running": progress.get("baseline_running", False),
    }


def _ensure_session_meta_for_listing(project_id: str) -> bool:
    """Create session_meta.json for legacy/orphan project dirs that have uploads only."""
    if session_meta_path(project_id).exists():
        return True
    root = project_dir(project_id)
    if not root.exists():
        return False
    uploads = root / "uploads"
    if not uploads.is_dir():
        return False
    files = sorted(f for f in uploads.iterdir() if f.is_file())
    if not files:
        return False
    write_session_meta(
        project_id,
        dataset_name=files[0].name,
        source="upload",
        dataset_path=str(files[0]),
    )
    return True


def list_sessions() -> dict[str, Any]:
    lake = get_data_lake_path()
    root = lake / "projects"
    active: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    skipped: list[str] = []
    if not root.exists():
        return {"active": active, "completed": completed, "data_lake_path": str(lake)}
    dirs = sorted(
        (p for p in root.iterdir() if p.is_dir() and p.name.startswith("proj_")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for p in dirs:
        pid = p.name
        _ensure_session_meta_for_listing(pid)
        try:
            summary = _session_summary(pid, require_meta=True)
        except Exception:
            skipped.append(pid)
            continue
        if not summary:
            continue
        if summary["category"] == "completed":
            completed.append(summary)
        else:
            active.append(summary)
    out: dict[str, Any] = {"active": active, "completed": completed, "data_lake_path": str(lake)}
    if skipped:
        out["skipped_project_ids"] = skipped[:20]
    return out


def get_session_detail(
    project_id: str,
    *,
    activity_log_tail: int = 350,
    include_traces: bool = True,
) -> dict[str, Any]:
    summary = _session_summary(project_id)
    if not summary:
        raise FileNotFoundError(project_id)
    from xagent.web.experiment_cache import get_experiments_df

    from xagent.shared.json_util import sanitize_for_json

    df = get_experiments_df(project_id)
    progress = get_project_progress(project_id, experiments_df=df)
    runs = sanitize_for_json(df.to_dict(orient="records")) if not df.empty else []
    # AI Generated Start — align API field names with UI (round_id → search_round)
    for run in runs:
        if run.get("search_round") is None and run.get("round_id") is not None:
            run["search_round"] = run["round_id"]
    # AI Generated End
    spec = load_task_spec(project_id)
    from xagent.m11_workflow.engine import get_project_state
    from xagent.m2_meta.baselines import load_plan
    from xagent.m2_meta.manifest import load_manifest
    from xagent.shared.llm_trace import list_llm_traces
    from xagent.m6_loop.mog_graph import build_experiment_graph

    wf_state = get_project_state(project_id).value
    manifest = load_manifest(project_id)
    plan = load_plan(project_id)
    from xagent.m6_loop.search_rounds import list_rounds
    from xagent.m6_loop.reader_hints import load_external_hints
    from xagent.m11_workflow.engine import _load_state_doc
    from xagent.m5_reflection.challenge import load_latest_challenge_report
    from xagent.m5_reflection.review_chat import load_review_session
    from xagent.web.ui_state import get_ui_state

    wf_doc = _load_state_doc(project_id)
    challenge_report = load_latest_challenge_report(project_id)
    review_session = load_review_session(project_id)
    from xagent.m5_reflection.search_summary import load_search_summary

    search_summary = load_search_summary(project_id)

    return {
        **summary,
        "progress": progress,
        "ui_state": get_ui_state(project_id),
        "challenge_report": challenge_report,
        "review_session": review_session,
        "review": {
            "challenge_done": bool(wf_doc.get("challenge_done")),
            "challenge_ready": challenge_report is not None,
            "auto_fixable": bool(challenge_report.get("auto_fixable")) if challenge_report else False,
            "user_ack": bool(wf_doc.get("user_ack")),
            "has_session": review_session is not None,
            "round_review_waiting": bool((get_ui_state(project_id).get("round_review") or {}).get("waiting")),
        },
        "task_spec": spec,
        "manifest": manifest,
        "has_manifest": manifest is not None,
        "training_runs": runs,
        "search_rounds": list_rounds(project_id, tail=30),
        "experiment_graph": build_experiment_graph(project_id, experiments_df=df),
        "reader_hints": load_external_hints(project_id),
        "activity_log": _activity_log_for_detail(project_id, tail_lines=activity_log_tail),
        "llm_traces": list_llm_traces(project_id, tail=30) if include_traces else [],
        "search_summary": search_summary,
        "final_summary": search_summary,
    }


def delete_session(project_id: str) -> None:
    if not project_id.startswith("proj_"):
        raise ValueError("invalid session id")
    root = project_dir(project_id)
    if not root.exists():
        raise FileNotFoundError(project_id)
    shutil.rmtree(root)
# AI Generated End
