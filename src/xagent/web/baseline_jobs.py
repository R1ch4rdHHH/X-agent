# AI Generated Start
"""Background baseline training (manifest baselines list)."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from xagent.m11_workflow.engine import _baselines_done, _run_baselining, advance_workflow, get_project_state
from xagent.m2_meta.baselines import load_plan
from xagent.m2_meta.manifest import sync_manifest_to_task_spec
from xagent.shared.stores import ExperimentStore
from xagent.web.progress import _baseline_progress, _parse_params
from xagent.web.sessions import append_session_log
from xagent.web.ui_state import clear_pending_task, set_pending_task

_lock = threading.Lock()
_running: set[str] = set()


def is_baseline_running(project_id: str) -> bool:
    with _lock:
        return project_id in _running


def release_baseline_worker(project_id: str) -> None:
    """Allow a new baseline worker after cancel or stuck worker."""
    with _lock:
        _running.discard(project_id)


def _has_baseline_experiments(project_id: str) -> bool:
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return False
    for _, row in df.iterrows():
        if _parse_params(row.get("params_json")).get("is_baseline"):
            return True
    return False


def _wait_for_baseline_experiments(project_id: str, *, timeout_sec: float = 7200, poll_sec: float = 1.0) -> None:
    import time

    from xagent.shared.stores import ExperimentStore
    from xagent.web.experiment_reconcile import reconcile_superseded_baselines
    from xagent.web.progress import _baselines_settled

    repair_attempted = False
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        plan = load_plan(project_id)
        df = ExperimentStore().get_experiments(project_id)
        if plan and _baselines_done(project_id, plan):
            reconcile_superseded_baselines(project_id)
            return
        reconcile_superseded_baselines(project_id)
        df = ExperimentStore().get_experiments(project_id)
        if plan and _baselines_settled(project_id, plan, df):
            bl_prog = _baseline_progress(project_id, plan, df)
            failed = [
                it.get("name")
                for it in (bl_prog.get("items") or [])
                if not it.get("done")
            ]
            append_session_log(
                project_id,
                f"基线实验已结束（未全部成功）: {', '.join(str(x) for x in failed) or 'unknown'}",
            )
            _reflect_failed_baselines(project_id, bl_prog)
            return
        if not repair_attempted and _try_repair_failed_baselines(project_id):
            repair_attempted = True
            append_session_log(project_id, "已触发基线自动修正，正在重试失败基线")
            _run_baselining(project_id)
        time.sleep(poll_sec)


def _read_text_safe(path_like: str | None) -> str:
    if not path_like:
        return ""
    if "\n" in path_like or "Traceback" in path_like:
        return path_like
    try:
        p = Path(path_like)
        if p.exists() and p.is_file():
            return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""
    return ""


def _reflect_failed_baselines(project_id: str, bl_progress: dict[str, Any]) -> None:
    """P2: lightweight reflect on failed baseline runs (no search mutations)."""
    failed_ids: list[str] = []
    for it in bl_progress.get("items") or []:
        if it.get("done"):
            continue
        eid = it.get("experiment_id")
        if eid:
            failed_ids.append(str(eid))
    if not failed_ids:
        return
    try:
        from xagent.m5_reflection.insights import reflect_on_round

        reflect_on_round(
            project_id,
            0,
            failed_ids,
            proposal_brief="基线实验失败诊断（Model Zoo round-0）",
            parent_experiment_id=None,
        )
    except Exception:
        pass


def _try_repair_failed_baselines(project_id: str) -> bool:
    """
    Auto-fix known baseline failures and let worker retry once.

    Note: baseline stage itself does not call LLM code-repair; this path is deterministic.
    """
    df = ExperimentStore().get_experiments(project_id)
    if df.empty:
        return False
    has_failed_baseline = False
    has_active = False
    need_fix_out_dim = False
    for _, row in df.iterrows():
        params = _parse_params(row.get("params_json"))
        if not params.get("is_baseline"):
            continue
        status = str(row.get("status") or "")
        if status in ("running", "queued"):
            has_active = True
            continue
        if status not in ("failed_error", "failed_oom"):
            continue
        has_failed_baseline = True
        log_text = _read_text_safe(str(row.get("error_log") or ""))
        if "multiclass 需要 out_features>=2" in log_text:
            need_fix_out_dim = True
        if "has no len" in log_text and "IterableDataset" in log_text:
            from pathlib import Path
            import shutil

            from xagent.m4_codegen.compile import _CONTRACT_TRAIN
            from xagent.shared.paths import project_dir

            root = project_dir(project_id) / "code_bundle"
            if _CONTRACT_TRAIN.is_file() and root.is_dir():
                for bundle in root.iterdir():
                    if bundle.is_dir():
                        shutil.copy2(_CONTRACT_TRAIN, bundle / "train.py")
                append_session_log(project_id, "已更新 contract 训练脚本（IterableDataset 评估修复）")
                return True
    if has_active or not has_failed_baseline:
        return False
    if need_fix_out_dim:
        sync_manifest_to_task_spec(project_id)
        append_session_log(
            project_id,
            "检测到多分类 out_features 配置错误，已修正 Manifest 并准备重试",
        )
        return True
    return False


def ensure_baseline_run(project_id: str) -> bool:
    """Start baseline worker if not already running. Returns True if started or already running."""
    sync_manifest_to_task_spec(project_id)
    plan = load_plan(project_id)
    if not plan or not plan.get("baselines") or _baselines_done(project_id, plan):
        return False
    with _lock:
        if project_id in _running:
            return True
        _running.add(project_id)

    def worker() -> None:
        try:
            set_pending_task(
                project_id,
                "baselining",
                phase="baselining",
                label="基线实验进行中…",
            )
            if not _has_baseline_experiments(project_id):
                append_session_log(project_id, "开始运行 Manifest 基线实验")
            else:
                append_session_log(project_id, "继续/重试未完成的基线实验")
            _run_baselining(project_id)
            _wait_for_baseline_experiments(project_id)
            plan2 = load_plan(project_id)
            if plan2 and _baselines_done(project_id, plan2):
                before = get_project_state(project_id)
                after = advance_workflow(project_id)
                if after != before:
                    append_session_log(
                        project_id,
                        f"基线完成，工作流: {before.value} → {after.value}",
                    )
        except Exception as exc:
            append_session_log(project_id, f"基线实验异常: {exc}")
        finally:
            clear_pending_task(project_id)
            release_baseline_worker(project_id)

    threading.Thread(target=worker, daemon=True).start()
    return True
# AI Generated End
