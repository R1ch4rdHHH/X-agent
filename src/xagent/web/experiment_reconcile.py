# AI Generated Start
"""Mark orphaned running/queued experiments failed so baselines can retry."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from xagent.m8_sandbox.stream_runner import read_run_progress
from xagent.m2_meta.manifest import load_manifest
from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore
from xagent.shared.stores.experiment_store import TERMINAL
from xagent.web.progress import _baseline_progress, _parse_params


def _parse_iso(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _progress_age_sec(progress: dict[str, Any] | None) -> float | None:
    if not progress:
        return None
    dt = _parse_iso(str(progress.get("updated_at") or ""))
    if dt is None:
        return None
    return (datetime.now(timezone.utc) - dt).total_seconds()


def reconcile_superseded_baselines(project_id: str) -> int:
    """Fail duplicate baseline rows when manifest baseline already succeeded elsewhere."""
    manifest = load_manifest(project_id)
    if not manifest:
        return 0
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        return 0
    # AI Generated Start
    canonical: dict[str, str] = {}
    for _, row in df.iterrows():
        params = _parse_params(row.get("params_json"))
        if not params.get("is_baseline"):
            continue
        if str(row.get("status") or "") != "succeeded":
            continue
        bname = str(params.get("baseline_name") or "")
        eid = str(row.get("experiment_id") or "")
        if bname and eid:
            canonical.setdefault(bname, eid)
    # AI Generated End
    if not canonical:
        return 0
    healed_ids: set[str] = set()
    note = (
        f"\n[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}] "
        "该基线已有成功运行，本条重复排队/运行记录已取消。\n"
    )
    for _, row in df.iterrows():
        params = _parse_params(row.get("params_json"))
        if not params.get("is_baseline"):
            continue
        bname = str(params.get("baseline_name") or "")
        keep_id = canonical.get(bname)
        if not keep_id:
            continue
        eid = str(row.get("experiment_id", ""))
        if not eid or eid == keep_id:
            continue
        # AI Generated Start
        if eid in healed_ids:
            continue
        # AI Generated End
        status = str(row.get("status") or "")
        # AI Generated Start
        if status not in ("queued", "running"):
            continue
        if status in TERMINAL:
            continue
        # AI Generated End
        log_path = artifact_dir(project_id, eid) / "logs.txt"
        if log_path.exists():
            with log_path.open("a", encoding="utf-8") as f:
                f.write(note)
        store.update_experiment_status(
            project_id,
            eid,
            status="failed_error",
            error_log=str(log_path) if log_path.exists() else "superseded baseline duplicate",
        )
        healed_ids.add(eid)
    return len(healed_ids)


def reconcile_stale_experiments(
    project_id: str,
    *,
    stale_running_sec: float = 600.0,
    stale_start_sec: float = 300.0,
) -> int:
    """Fail experiments stuck in running/queued with no progress. Returns count updated."""
    reconcile_superseded_baselines(project_id)
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        return 0
    healed = 0
    for _, row in df.iterrows():
        status = str(row.get("status") or "")
        if status not in ("running", "queued"):
            continue
        eid = str(row.get("experiment_id", ""))
        if not eid:
            continue
        art = artifact_dir(project_id, eid)
        progress = read_run_progress(art)
        age = _progress_age_sec(progress)
        created = row.get("created_at")
        try:
            created_age = (
                datetime.now(timezone.utc) - pd_timestamp(created).astimezone(timezone.utc)
            ).total_seconds()
        except Exception:
            created_age = stale_running_sec + 1

        pct = int((progress or {}).get("pct") or 0)
        msg = str((progress or {}).get("message") or "")
        stuck_at_start = pct <= 0 and msg in ("", "启动中…", "启动中...")
        threshold = stale_start_sec if stuck_at_start else stale_running_sec
        ref_age = age if age is not None else created_age
        if ref_age < threshold:
            continue
        log_path = art / "logs.txt"
        note = (
            f"\n[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}] "
            f"训练子进程无进展已超过 {int(threshold)}s，已标记为失败（可刷新后重试基线）。\n"
        )
        if log_path.exists():
            with log_path.open("a", encoding="utf-8") as f:
                f.write(note)
        else:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(note, encoding="utf-8")
        prog_path = art / "progress.json"
        prog_path.write_text(
            json.dumps(
                {
                    "pct": 100,
                    "message": "已超时（无进展）",
                    "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        store.update_experiment_status(
            project_id,
            eid,
            status="failed_error",
            error_log=str(log_path),
        )
        healed += 1
    return healed


def pd_timestamp(ts: Any) -> datetime:
    import pandas as pd

    t = pd.Timestamp(ts)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return t.to_pydatetime()
# AI Generated End
