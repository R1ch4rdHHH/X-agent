# AI Generated Start
"""Aggregate project experiment & workflow progress for Web UI."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from xagent.m1_task.task_spec import load_task_spec
from xagent.m2_meta.baselines import load_plan
from xagent.m2_meta.manifest import load_manifest
from xagent.m11_workflow.engine import _load_state_doc, get_project_state
from xagent.shared.config import load_config
from xagent.m8_sandbox.stream_runner import read_run_progress
from xagent.shared.paths import artifact_dir, project_dir
from xagent.shared.stores.experiment_store import ExperimentStore, TERMINAL
from xagent.shared.types import ProjectState
from xagent.web.ui_state import get_pending_task

WORKFLOW_PIPELINE: list[tuple[str, str]] = [
    ("init", "初始化"),
    ("awaiting_intent", "业务意图"),
    ("task_define", "任务定义"),
    ("manifest_ready", "Manifest"),
    ("baselining", "基线实验"),
    ("searching", "内层搜索"),
    ("optimizing", "优化"),
    ("task_review", "任务审查"),
    ("task_revise", "修订 Spec"),
    ("final_eval", "终评"),
    ("completed", "完成"),
]


def _parse_params(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}
    return {}


_BASELINE_STATUS_RANK: dict[str, int] = {
    "succeeded": 50,
    "running": 40,
    "queued": 30,
    "failed_oom": 10,
    "failed_error": 10,
    "pending": 0,
}


def _row_matches_baseline(row: pd.Series, name: str, btype: str, b: dict[str, Any]) -> bool:
    params = _parse_params(row.get("params_json"))
    if params.get("is_baseline") and params.get("baseline_name") == name:
        return True
    if params.get("is_baseline"):
        return False
    if btype == "ml" and row.get("runner_type") == "ml":
        return True
    if btype == "zoo" and row.get("runner_type") == "nn":
        tid = str(b.get("template_id") or "")
        if params.get("template_id") == tid and params.get("is_baseline"):
            return True
        dy = str(row.get("dsl_yaml") or "")
        return tid in dy or name in dy
    if btype == "nn" and row.get("runner_type") == "nn" and not row.get("directive_id"):
        dy = str(row.get("dsl_yaml") or "")
        return name in dy or b.get("name", "") in dy
    return False


def _best_baseline_row(df: pd.DataFrame, name: str, btype: str, b: dict[str, Any]) -> pd.Series | None:
    best: pd.Series | None = None
    best_rank = -1
    for _, row in df.iterrows():
        if not _row_matches_baseline(row, name, btype, b):
            continue
        st = str(row.get("status") or "pending")
        rank = _BASELINE_STATUS_RANK.get(st, 5)
        if rank > best_rank:
            best_rank = rank
            best = row
    return best


def _baseline_progress(project_id: str, manifest: dict[str, Any] | None, df: pd.DataFrame) -> dict[str, Any]:
    if not manifest:
        return {"total": 0, "done": 0, "items": []}
    baselines = manifest.get("baselines") or []
    items: list[dict[str, Any]] = []
    for b in baselines:
        name = str(b.get("name") or b.get("model_name") or "baseline")
        btype = b.get("type")
        template_id = b.get("template_id")
        if not btype:
            if b.get("runner"):
                btype = "ml"
            elif b.get("template_id"):
                btype = "zoo"
            elif b.get("dsl"):
                btype = "nn"
            else:
                btype = "unknown"
        label_suffix = f" · {template_id}" if template_id and btype == "zoo" else ""
        status = "pending"
        done = False
        experiment_id: str | None = None
        if not df.empty:
            row = _best_baseline_row(df, name, btype, b)
            if row is not None:
                experiment_id = str(row.get("experiment_id", ""))
                st = str(row.get("status", ""))
                status = st
                done = st == "succeeded"
        items.append(
            {
                "name": name,
                "type": btype,
                "template_id": template_id,
                "label": f"{name}{label_suffix}" if label_suffix else name,
                "done": done,
                "status": status,
                "experiment_id": experiment_id,
            }
        )
    done_count = sum(1 for x in items if x["done"])
    return {"total": len(items), "done": done_count, "items": items}


def _baselines_settled(project_id: str, manifest: dict[str, Any] | None, df: pd.DataFrame) -> bool:
    """True when every planned baseline has a terminal experiment (success or failure)."""
    bl = _baseline_progress(project_id, manifest, df)
    items = bl.get("items") or []
    if not items:
        return False
    terminal = frozenset({"succeeded", "failed_error", "failed_oom", "cancelled"})
    for it in items:
        st = str(it.get("status") or "pending")
        if st == "pending" or st not in terminal:
            return False
    return True


def _avg_training_sec(df: pd.DataFrame) -> float:
    if df.empty:
        return 90.0
    ok = df[df["status"] == "succeeded"]["execution_time_sec"].dropna()
    if ok.empty:
        return 90.0
    return max(float(ok.mean()), 15.0)


def _parse_ts(ts: Any) -> datetime | None:
    if ts is None:
        return None
    try:
        t = pd.Timestamp(ts)
        if t.tzinfo is None:
            t = t.tz_localize("UTC")
        return t.to_pydatetime()
    except Exception:
        return None


def _current_task(
    project_id: str,
    wf: ProjectState,
    manifest: dict[str, Any] | None,
    df: pd.DataFrame,
    pending: dict[str, Any] | None,
    baselines: dict[str, Any],
) -> dict[str, Any]:
    baseline_items = baselines.get("items") or []
    total_bl = baselines.get("total") or 0
    done_bl = baselines.get("done") or 0

    if pending:
        task: dict[str, Any] = {
            "kind": pending.get("type", "task"),
            "label": pending.get("label", "进行中"),
            "phase": pending.get("phase", "running"),
            "started_at": pending.get("started_at"),
            "progress_pct": None,
            "eta_at": None,
        }
        if pending.get("type") == "baselining" or pending.get("phase") == "baselining":
            task["kind"] = "baselining"
            task["baseline_items"] = baseline_items
            if total_bl:
                task["progress_pct"] = int(100 * done_bl / total_bl)
                task["label"] = f"基线实验 {done_bl}/{total_bl}"
            if int(pending.get("experiments_active") or 0) > 0:
                task["label"] = (
                    f"{task['label']} · {pending['experiments_active']} 个训练进行中"
                )
            return task
        if pending.get("phase") == "llm":
            task["progress_pct"] = 35
            started = _parse_ts(pending.get("started_at"))
            if started:
                task["eta_at"] = (started + timedelta(seconds=45)).strftime("%Y-%m-%dT%H:%M:%SZ")
        elif int(pending.get("experiments_active") or 0) > 0:
            task["progress_pct"] = 60
            task["label"] = f"{task['label']} · {pending['experiments_active']} 个训练进行中"
        return task

    if not df.empty:
        running = df[df["status"].isin(["running", "queued"])]
        if not running.empty:
            row = running.iloc[0]
            eid = str(row.get("experiment_id", ""))
            run_prog = read_run_progress(artifact_dir(project_id, eid)) if eid else None
            pct = run_prog.get("pct") if run_prog else (50 if row.get("status") == "running" else 15)
            msg = (run_prog or {}).get("message") or ""
            started = _parse_ts(row.get("created_at"))
            avg = _avg_training_sec(df)
            eta_at = None
            if started and pct is not None and pct < 100:
                remain = max(0.0, avg * (100 - float(pct)) / 100.0)
                eta_at = (started + timedelta(seconds=remain)).strftime("%Y-%m-%dT%H:%M:%SZ")
            params = _parse_params(row.get("params_json"))
            if params.get("is_baseline"):
                label = f"基线 {params.get('baseline_name', '实验')}"
            else:
                label = f"训练 {row.get('runner_type', 'nn')}"
            if msg:
                label = f"{label} · {msg}"
            kind = "baselining" if params.get("is_baseline") else "training"
            return {
                "kind": kind,
                "label": label,
                "experiment_id": eid,
                "phase": "training" if kind == "training" else "baselining",
                "started_at": str(row.get("created_at", "")),
                "progress_pct": pct,
                "eta_at": eta_at,
                "run_progress": run_prog,
                "baseline_items": baseline_items if kind == "baselining" else None,
            }

    if wf == ProjectState.BASELINING and manifest and total_bl and done_bl < total_bl:
        pct = int(100 * done_bl / total_bl) if total_bl else 0
        remaining = total_bl - done_bl
        eta_at = (
            datetime.now(timezone.utc) + timedelta(seconds=_avg_training_sec(df) * remaining)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {
            "kind": "baselining",
            "label": f"基线实验 {done_bl}/{total_bl}（等待启动或完成）",
            "phase": "baselining",
            "progress_pct": pct,
            "eta_at": eta_at,
            "baseline_items": baseline_items,
        }

    wf_label = next((lbl for code, lbl in WORKFLOW_PIPELINE if code == wf.value), "等待操作")
    return {
        "kind": "idle",
        "label": wf_label,
        "phase": "idle",
        "progress_pct": None,
        "eta_at": None,
    }


def _read_activity_tail(project_id: str, tail: int) -> str:
    log_path = project_dir(project_id) / "activity.log"
    if not log_path.exists():
        return ""
    lines = log_path.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[-tail:])


def _recent_logs(project_id: str, df: pd.DataFrame, *, tail: int = 40) -> dict[str, str]:
    activity = _read_activity_tail(project_id, tail)
    training = ""
    active_id = ""
    if not df.empty:
        active = df[df["status"].isin(["running", "queued"])]
        if not active.empty:
            active_id = str(active.iloc[0].get("experiment_id", ""))
    if active_id:
        log_path = artifact_dir(project_id, active_id) / "logs.txt"
        if log_path.exists():
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            training = "\n".join(lines[-tail:])
    return {"activity": activity, "training": training, "experiment_id": active_id}


def _active_run(project_id: str, df: pd.DataFrame) -> dict[str, Any] | None:
    if df.empty:
        return None
    running = df[df["status"].isin(["running", "queued"])]
    if running.empty:
        return None
    row = running.iloc[0]
    eid = str(row.get("experiment_id", ""))
    if not eid:
        return None
    prog = read_run_progress(artifact_dir(project_id, eid)) or {}
    params = _parse_params(row.get("params_json"))
    return {
        "experiment_id": eid,
        "status": str(row.get("status", "")),
        "runner_type": row.get("runner_type"),
        "pct": prog.get("pct"),
        "message": prog.get("message") or "",
        "primary_score": row.get("primary_score"),
        "is_baseline": bool(params.get("is_baseline")),
        "baseline_name": params.get("baseline_name"),
        "code_bundle_path": params.get("code_bundle_path"),
        "ml_runner": params.get("ml_runner"),
    }


def get_project_progress(project_id: str, experiments_df: Any | None = None) -> dict[str, Any]:
    from xagent.web.experiment_reconcile import reconcile_stale_experiments

    reconcile_stale_experiments(project_id)
    cfg = load_config()
    budget_total = int(cfg.get("search", {}).get("budget_total", 50))
    store = ExperimentStore()
    if experiments_df is not None:
        df = experiments_df
    else:
        from xagent.web.experiment_cache import get_experiments_df

        df = get_experiments_df(project_id)
    snap = store.rebuild_m6a_state(project_id, budget_total=budget_total)
    wf = get_project_state(project_id)
    doc = _load_state_doc(project_id)
    manifest = load_manifest(project_id)
    plan = load_plan(project_id)
    root = project_dir(project_id)

    by_status: dict[str, int] = {}
    if not df.empty:
        for s in df["status"].fillna("unknown").astype(str):
            by_status[s] = by_status.get(s, 0) + 1

    active = 0
    if not df.empty:
        active = int(df["status"].isin(["queued", "running"]).sum())

    recent: list[dict[str, Any]] = []
    if not df.empty:
        for _, row in df.sort_values("created_at", ascending=False).head(8).iterrows():
            recent.append(
                {
                    "experiment_id": str(row.get("experiment_id", "")),
                    "runner_type": row.get("runner_type"),
                    "status": row.get("status"),
                    "primary_score": row.get("primary_score"),
                    "created_at": str(row.get("created_at", "")),
                }
            )

    best = store.get_best_experiment(project_id)
    baselines = _baseline_progress(project_id, plan, df)
    pending = get_pending_task(project_id)
    current_task = _current_task(project_id, wf, manifest, df, pending, baselines)
    recent_logs = _recent_logs(project_id, df)
    active_run = _active_run(project_id, df)
    pipeline_idx = 0
    for i, (code, _) in enumerate(WORKFLOW_PIPELINE):
        if code == wf.value:
            pipeline_idx = i
            break

    from xagent.web.baseline_jobs import is_baseline_running

    return {
        "project_id": project_id,
        "workflow": {
            "state": wf.value,
            "reason": str(doc.get("reason", "")),
            "pipeline": [{"code": c, "label": l} for c, l in WORKFLOW_PIPELINE],
            "current_index": pipeline_idx,
        },
        "search": {
            "budget_used": int(snap.get("budget_used") or 0),
            "budget_total": int(snap.get("budget_total") or budget_total),
            "best_experiment_id": snap.get("best_experiment_id"),
            "best_primary_score": float(best["primary_score"])
            if best and best.get("primary_score") is not None
            else None,
            "performance_trend": snap.get("performance_trend"),
            "failed_experiments": snap.get("failed_experiments") or {},
        },
        "experiments": {
            "total": len(df),
            "active": active,
            "terminal": int(df["status"].isin(TERMINAL).sum()) if not df.empty else 0,
            "by_status": by_status,
            "recent": recent,
        },
        "baselines": baselines,
        "baseline_running": is_baseline_running(project_id),
        "current_task": current_task,
        "pending_task": pending,
        "active_run": active_run,
        "recent_logs": recent_logs,
        "checklist": {
            "task_spec": load_task_spec(project_id) is not None,
            "manifest": manifest is not None,
            "baselines": bool(plan and plan.get("baselines")),
            "diagnostic": (root / "data_diagnostic.json").exists(),
        },
    }
# AI Generated End
