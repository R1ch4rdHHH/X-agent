# AI Generated Start
"""Mission read model and action helpers for the web layer."""

from __future__ import annotations

from typing import Any

from xagent.shared.config import load_config
from xagent.shared.json_util import sanitize_for_json
from xagent.web.contracts import (
    build_actions,
    build_attention_queue,
    build_mission_status,
    build_sections,
)
from xagent.web.event_store import list_events
from xagent.web.job_records import get_latest_failed_job
from xagent.web.job_service import queue_health, reconcile_active_job
from xagent.shared.paths import project_dir
from xagent.m11_workflow.engine import get_project_state
from xagent.web.sessions import get_session_detail


def _minimal_session_detail(project_id: str, *, note: str = "") -> dict[str, Any]:
    """Fallback session payload when full detail load fails but project dir exists."""
    wf = get_project_state(project_id).value
    return {
        "session_id": project_id,
        "display_name": project_id,
        "workflow_state": wf,
        "category": "active",
        "progress": {},
        "training_runs": [],
        "search_rounds": [],
        "activity_log": note,
        "has_manifest": False,
        "has_task_spec": False,
    }


def _failure_diagnostics(detail: dict[str, Any]) -> list[dict[str, Any]]:
    runs = detail.get("training_runs") or []
    groups: dict[str, int] = {}
    for run in runs:
        status = str(run.get("status") or "")
        if not status.startswith("failed"):
            continue
        raw = run.get("error_log") or run.get("error") or run.get("status_detail") or status
        sig = str(raw).splitlines()[0][:120] or status
        groups[sig] = groups.get(sig, 0) + 1
    return [
        {"signature": sig, "count": count, "target_tab": "logs"}
        for sig, count in sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    ]


def build_project_snapshot(
    project_id: str,
    *,
    sections: frozenset[str] | None = None,
    poll_mode: bool = False,
) -> dict[str, Any]:
    if not project_dir(project_id).exists():
        raise FileNotFoundError(project_id)
    web_cfg = (load_config().get("web") or {})
    poll_tail = int(web_cfg.get("snapshot_poll_activity_tail") or 80)
    activity_tail = poll_tail if poll_mode else 350
    include_traces = not poll_mode and (sections is None or "traces" in sections)
    attention_note: dict[str, Any] | None = None
    try:
        detail = get_session_detail(
            project_id,
            activity_log_tail=activity_tail,
            include_traces=include_traces,
        )
    except FileNotFoundError:
        raise
    except Exception as exc:
        detail = _minimal_session_detail(project_id, note=f"快照部分加载失败: {exc}")
        try:
            from xagent.shared.stores import ExperimentStore

            df = ExperimentStore().get_experiments(project_id)
            if not df.empty:
                detail["training_runs"] = sanitize_for_json(df.to_dict(orient="records"))
        except Exception:
            pass
        attention_note = {
            "kind": "snapshot_degraded",
            "severity": "warning",
            "message": "任务数据未完整加载，实验列表可能为空；请刷新或检查 data_lake 路径",
            "target_tab": "overview",
        }
    active_job = reconcile_active_job(project_id)
    last_failed_job = None if active_job else get_latest_failed_job(project_id)
    # AI Generated Start
    detail = {**detail, "active_job": active_job, "last_failed_job": last_failed_job}
    sections = build_sections(detail)
    # AI Generated End
    attention = build_attention_queue(detail)
    if attention_note:
        attention.append(attention_note)
    if active_job and active_job.get("status") == "lost":
        attention.append(
            {
                "kind": "worker_lost",
                "severity": "error",
                "message": "后台 Worker 状态丢失，可取消后重试",
                "target_tab": "logs",
            }
        )
    elif active_job and active_job.get("status") in ("queued", "running", "retrying", "cancelling"):
        attention.append(
            {
                "kind": "worker_status",
                "severity": "info",
                "message": f"后台任务 {active_job.get('status')}（{str(active_job.get('job_id', ''))[:8]}）",
                "target_tab": "logs",
            }
        )
    elif last_failed_job:
        err = str(last_failed_job.get("error") or "搜索失败")
        attention.append(
            {
                "kind": "search_failed",
                "severity": "error",
                "message": f"上一轮搜索失败：{err[:200]}",
                "target_tab": "logs",
            }
        )
    snapshot = {
        # AI Generated Start
        "schema_version": 2,
        # AI Generated End
        "project_id": project_id,
        "session": detail,
        "mission": build_mission_status(detail),
        "sections": sections,
        "actions": build_actions(detail),
        "attention_queue": attention,
        "events": list_events(project_id, tail=80),
        "active_job": active_job,
        "last_failed_job": last_failed_job,
        "queue": queue_health(),
        # AI Generated Start
        "job": active_job,
        "artifacts": {
            "summary": bool(
                detail.get("summary")
                or detail.get("final_summary")
                or (detail.get("search_summary") or {}).get("markdown")
            ),
            "manifest": bool(detail.get("manifest") or detail.get("has_manifest")),
            "task_spec": bool(detail.get("task_spec") or detail.get("has_task_spec")),
        },
        # AI Generated End
        "failure_diagnostics": _failure_diagnostics(detail),
    }
    return sanitize_for_json(snapshot)


def section_by_id(snapshot: dict[str, Any], section_id: str) -> dict[str, Any]:
    for section in snapshot.get("sections") or []:
        if section.get("id") == section_id:
            return section
    return {}


# AI Generated End
