# AI Generated Start
"""M11 workflow state machine — baselines, search, outer loop (M5b)."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from xagent.m2_meta.baselines import ensure_baselines_for_project, load_plan
from xagent.m2_meta.manifest import ensure_manifest_for_project, load_manifest
from xagent.shared.config import load_config
from xagent.shared.paths import project_dir
from xagent.shared.stores import ExperimentStore
from xagent.shared.types import ProjectState


# AI Generated Start
def load_task_spec(project_id: str) -> dict[str, Any] | None:
    from xagent.m1_task.task_spec import load_task_spec as _load_task_spec

    return _load_task_spec(project_id)
# AI Generated End


def _state_path(project_id: str) -> Path:
    return project_dir(project_id) / "workflow_state.json"


def _load_state_doc(project_id: str) -> dict[str, Any]:
    path = _state_path(project_id)
    if not path.exists():
        return {"state": ProjectState.INIT.value, "reason": "created"}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_state_doc(project_id: str, state: ProjectState, reason: str = "", **extra: Any) -> None:
    root = project_dir(project_id)
    root.mkdir(parents=True, exist_ok=True)
    doc = _load_state_doc(project_id)
    doc["state"] = state.value
    doc["reason"] = reason
    doc.update(extra)
    _state_path(project_id).write_text(json.dumps(doc, indent=2), encoding="utf-8")


def get_project_state(project_id: str) -> ProjectState:
    doc = _load_state_doc(project_id)
    try:
        return ProjectState(doc.get("state", ProjectState.INIT.value))
    except ValueError:
        return ProjectState.INIT


def transition(project_id: str, to_state: ProjectState, reason: str = "", **extra: Any) -> ProjectState:
    _save_state_doc(project_id, to_state, reason, **extra)
    return to_state


def should_task_review(project_id: str) -> bool:
    cfg = load_config()
    stagnation = int(cfg.get("search", {}).get("stagnation_rounds", 10))
    store = ExperimentStore()
    snap = store.rebuild_m6a_state(project_id, budget_total=int(cfg.get("search", {}).get("budget_total", 50)))
    failed = sum(int(v) for v in (snap.get("failed_experiments") or {}).values())
    used = int(snap.get("budget_used") or 0)
    if used and failed / used > 0.4:
        return True
    doc = _load_state_doc(project_id)
    if int(doc.get("stagnation_rounds", 0)) >= stagnation:
        return True
    return bool(doc.get("force_task_review"))


def _baselines_done(project_id: str, manifest: dict) -> bool:
    from xagent.web.progress import _baseline_progress

    df = ExperimentStore().get_experiments(project_id)
    bl = _baseline_progress(project_id, manifest, df)
    total = int(bl.get("total") or 0)
    if total == 0:
        return False
    return int(bl.get("done") or 0) >= total


def _resolve_baseline_dims(project_id: str, task_spec: dict, manifest: dict) -> tuple[int, int]:
    from xagent.m2_meta.manifest import _manifest_input_dim
    from xagent.shared.nn_output import infer_nn_output_dim

    input_dim = _manifest_input_dim(manifest)
    out_dim = infer_nn_output_dim(task_spec, project_id)
    return input_dim, out_dim


def _run_baseline_zoo(
    project_id: str,
    b: dict,
    task_spec: dict,
    *,
    params_json: dict[str, Any] | None = None,
) -> None:
    # AI Generated Start
    from xagent.m2_meta.manifest import load_manifest
    from xagent.m4_codegen.compile import dry_run_available
    from xagent.m6_loop.mock_executor import mock_execute_nn
    from xagent.m7_dispatch.runner import enqueue_and_run, use_mock_executor
    from xagent.models.compile_catalog import materialize_and_validate
    from xagent.models.experiment_planner import (
        PlanMode,
        config_artifact_yaml,
        make_baseline_directive,
        plan_experiment_configs,
    )
    from xagent.m1_task.task_spec import normalize_task_spec_zoo_fields
    # AI Generated End

    from xagent.web.sessions import append_session_log

    bname = str(b.get("name") or "baseline")
    tid = str(b.get("template_id") or "")
    bundle = project_dir(project_id) / "code_bundle" / bname
    ts = normalize_task_spec_zoo_fields({**task_spec, "project_id": project_id})
    manifest = load_manifest(project_id) or {}
    input_dim, out_dim = _resolve_baseline_dims(project_id, ts, manifest)
    directive = make_baseline_directive(template_id=tid or None)
    configs = plan_experiment_configs(
        project_id,
        ts,
        directive,
        input_dim=input_dim,
        out_dim=out_dim,
        plan_mode=PlanMode.BASELINE,
        template_id=tid or None,
    )
    if not configs:
        raise ValueError(f"no zoo baseline config for {bname}")
    cfg = configs[0]
    skip_dry = not dry_run_available()
    append_session_log(project_id, f"基线 {bname}（{getattr(cfg, 'template_id', tid)}）：物化 Model Zoo 代码包")
    materialize_and_validate(
        cfg,
        ts,
        str(bundle),
        project_id=project_id,
        skip_dry_run=skip_dry,
        baseline=True,
    )
    artifact_yaml = config_artifact_yaml(cfg)
    merged_params = {
        **(params_json or {}),
        "template_id": getattr(cfg, "template_id", tid),
        "baseline_generation": 0,
        "round_id": 0,
        "plan_mode": "baseline",
    }
    append_session_log(project_id, f"基线 {bname}：编译完成，提交训练")
    if use_mock_executor():
        mock_execute_nn(
            project_id,
            code_bundle_path=str(bundle),
            dsl_yaml=artifact_yaml,
            params_json=merged_params,
        )
    else:
        enqueue_and_run(
            project_id,
            runner_type="nn",
            code_bundle_path=str(bundle),
            dsl_yaml=artifact_yaml,
            skip_gpu_check=True,
            params_json=merged_params,
        )


def _run_baseline_nn_legacy(
    project_id: str,
    b: dict,
    task_spec: dict,
    *,
    params_json: dict[str, Any] | None = None,
) -> None:
    from xagent.m3_search.architectures import dsl_to_yaml
    from xagent.m4_codegen.compile import compile_and_validate, dry_run_available
    from xagent.m6_loop.mock_executor import mock_execute_nn
    from xagent.m7_dispatch.runner import enqueue_and_run, use_mock_executor
    from xagent.shared.dsl_models import ArchitectureDSL
    from xagent.web.sessions import append_session_log

    bname = b.get("name", "baseline")
    dsl = ArchitectureDSL.model_validate(b["dsl"])
    bundle = project_dir(project_id) / "code_bundle" / bname
    ts = {**task_spec, "project_id": project_id}
    skip_dry = not dry_run_available()
    append_session_log(project_id, f"基线 {bname}：编译 legacy DSL")
    compile_and_validate(dsl, ts, str(bundle), skip_dry_run=skip_dry)
    artifact_yaml = dsl_to_yaml(dsl)
    if use_mock_executor():
        mock_execute_nn(
            project_id,
            code_bundle_path=str(bundle),
            dsl_yaml=artifact_yaml,
            params_json=params_json,
        )
    else:
        enqueue_and_run(
            project_id,
            runner_type="nn",
            code_bundle_path=str(bundle),
            dsl_yaml=artifact_yaml,
            skip_gpu_check=True,
            params_json=params_json,
        )


def _pending_manifest_baselines(project_id: str, manifest: dict) -> list[dict[str, Any]]:
    from xagent.web.progress import _baseline_progress

    df = ExperimentStore().get_experiments(project_id)
    bl = _baseline_progress(project_id, manifest, df)
    items = bl.get("items") or []
    baselines = manifest.get("baselines") or []
    pending: list[dict[str, Any]] = []
    for b, item in zip(baselines, items):
        if item.get("done"):
            continue
        pending.append(b)
    return pending


def _run_single_baseline(project_id: str, b: dict[str, Any], task_spec: dict[str, Any]) -> None:
    # AI Generated Start
    from xagent.m7_dispatch.runner import enqueue_and_run, use_mock_executor
    from xagent.m6_loop.mock_executor import mock_execute_ml
    # AI Generated End

    bname = b.get("name", "baseline")
    base_params: dict[str, Any] = {"baseline_name": bname, "is_baseline": True}
    if b.get("type") == "ml":
        if use_mock_executor():
            mock_execute_ml(
                project_id,
                ml_runner=b.get("runner", "train_xgboost"),
                params_json=base_params,
            )
        else:
            enqueue_and_run(
                project_id,
                runner_type="ml",
                ml_runner=b.get("runner", "train_xgboost"),
                ml_config_json=b.get("config") or {},
                skip_gpu_check=True,
                params_json=base_params,
            )
    elif b.get("type") == "zoo":
        _run_baseline_zoo(project_id, b, task_spec, params_json=base_params)
    elif b.get("type") == "nn" and b.get("dsl"):
        from xagent.models.registry import prefer_zoo_over_dsl

        if prefer_zoo_over_dsl():
            migrated = dict(b)
            migrated["type"] = "zoo"
            from xagent.models.template_resolve import resolve_template_id

            migrated["template_id"] = migrated.get("template_id") or (
                (task_spec.get("model") or {}).get("template_id")
            ) or resolve_template_id(task_spec)
            _run_baseline_zoo(project_id, migrated, task_spec, params_json=base_params)
        else:
            _run_baseline_nn_legacy(project_id, b, task_spec, params_json=base_params)


def _run_baselining(project_id: str) -> None:
    manifest = load_plan(project_id)
    if not manifest:
        return
    pending = _pending_manifest_baselines(project_id, manifest)
    if not pending:
        return
    task_spec = load_task_spec(project_id) or {}
    exec_cfg = load_config().get("execution") or {}
    max_parallel = int(exec_cfg.get("baseline_max_parallel", 2))
    max_workers = max(1, min(len(pending), max_parallel))
    if max_workers == 1:
        for b in pending:
            _run_single_baseline(project_id, b, task_spec)
        return
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_run_single_baseline, project_id, b, task_spec): b.get("name", "baseline")
            for b in pending
        }
        for fut in as_completed(futures):
            fut.result()


def _register_best_if_ready(project_id: str) -> None:
    # AI Generated Start
    from xagent.m9_registry.registry import register_model
    # AI Generated End

    best = ExperimentStore().get_best_experiment(project_id)
    if not best:
        return
    eid = str(best["experiment_id"])
    art = project_dir(project_id) / "artifacts" / eid / "model_bundle"
    if art.is_dir():
        try:
            register_model(eid, project_id=project_id, loop_kind="inner_loop_best")
        except Exception:
            pass


def _assert_discriminative_paradigm(project_id: str) -> None:
    from xagent.m1_task.project import load_business_intent

    intent = load_business_intent(project_id)
    if str(intent.get("model_paradigm") or "discriminative") == "generative":
        raise ValueError("生成式模型管线尚未实现，请在业务意图中选择「判别式」")


def _enter_manifest(project_id: str, *, reason: str = "task_spec ready") -> ProjectState:
    """Generate manifest meta only; baselines are a separate manual step."""
    _assert_discriminative_paradigm(project_id)
    ensure_manifest_for_project(project_id)
    return transition(project_id, ProjectState.MANIFEST_READY, reason)


def _enter_baselining(project_id: str, *, reason: str = "user started baselines") -> ProjectState:
    """Require manifest_ready; create baselines plan and enqueue training (manual advance)."""
    _assert_discriminative_paradigm(project_id)
    if not load_manifest(project_id):
        raise ValueError("请先生成 Manifest（推进一步）")
    ensure_baselines_for_project(project_id)
    state = transition(project_id, ProjectState.BASELINING, reason)
    from xagent.web.baseline_jobs import ensure_baseline_run

    ensure_baseline_run(project_id)
    return state


def finish_inner_search(project_id: str) -> ProjectState:
    """User ends inner-loop search → final eval → completed (skip further rounds)."""
    state = get_project_state(project_id)
    if state not in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
        return state
    _register_best_if_ready(project_id)
    transition(project_id, ProjectState.FINAL_EVAL, "user finished inner search")
    return advance_workflow(project_id)


def advance_workflow(project_id: str, *, user_ack_task_review: bool = False) -> ProjectState:
    state = get_project_state(project_id)

    if state == ProjectState.INIT:
        from xagent.m1_task.intent import is_intent_completed

        if not is_intent_completed(project_id):
            return transition(project_id, ProjectState.AWAITING_INTENT, "awaiting intent")
        if load_task_spec(project_id):
            return _enter_manifest(project_id)
        return transition(project_id, ProjectState.TASK_DEFINE, "awaiting spec")

    if state == ProjectState.AWAITING_INTENT:
        return state

    if state == ProjectState.TASK_DEFINE:
        from xagent.m1_task.intent import is_intent_completed

        if not is_intent_completed(project_id):
            return transition(project_id, ProjectState.AWAITING_INTENT, "intent required")
        if load_task_spec(project_id):
            return _enter_manifest(project_id)
        return state

    if state == ProjectState.MANIFEST_READY:
        if load_manifest(project_id):
            return _enter_baselining(project_id)
        return _enter_manifest(project_id)

    if state == ProjectState.BASELINING:
        manifest = load_plan(project_id)
        if manifest and _baselines_done(project_id, manifest):
            cfg = load_config()
            if cfg.get("workflow", {}).get("task_review_after_baseline", True):
                # AI Generated Start
                from xagent.m5_reflection.challenge import apply_auto_fix, challenge_task
                # AI Generated End

                report = challenge_task(project_id)
                if report.auto_fixable:
                    apply_auto_fix(project_id, report)
                    return transition(project_id, ProjectState.SEARCHING, "auto-fixed after baseline review")
                from xagent.m5_reflection.review_chat import ensure_review_session

                ensure_review_session(project_id)
                return transition(
                    project_id,
                    ProjectState.TASK_REVIEW,
                    "baseline task review",
                    challenge_report=True,
                    challenge_done=True,
                )
            return transition(project_id, ProjectState.SEARCHING, "baselines done")
        return state

    if state == ProjectState.TASK_REVIEW:
        doc = _load_state_doc(project_id)
        if user_ack_task_review or doc.get("user_ack"):
            return transition(project_id, ProjectState.SEARCHING, "user acknowledged review", user_ack=True)
        if not doc.get("challenge_done"):
            # AI Generated Start
            from xagent.m5_reflection.challenge import apply_auto_fix, challenge_task
            # AI Generated End

            report = challenge_task(project_id)
            from xagent.m5_reflection.review_chat import ensure_review_session

            ensure_review_session(project_id)
            _save_state_doc(project_id, ProjectState.TASK_REVIEW, "challenge issued", challenge_done=True)
            if report.auto_fixable:
                apply_auto_fix(project_id, report)
                return transition(project_id, ProjectState.TASK_REVISE, "auto fix applied")
            return state
        return state

    if state == ProjectState.TASK_REVISE:
        if load_task_spec(project_id):
            return transition(project_id, ProjectState.SEARCHING, "spec revised")
        return state

    if state in (ProjectState.SEARCHING, ProjectState.OPTIMIZING):
        # AI Generated Start
        if should_task_review(project_id):
            from xagent.m5_reflection.review_chat import ensure_review_session

            ensure_review_session(project_id)
            return transition(project_id, ProjectState.TASK_REVIEW, "stagnation or failures", force_task_review=True)
        _register_best_if_ready(project_id)
        return state
        # AI Generated End

    if state == ProjectState.FINAL_EVAL:
        # AI Generated Start
        from xagent.m9_registry.registry import register_model
        # AI Generated End

        _register_best_if_ready(project_id)
        best = ExperimentStore().get_best_experiment(project_id)
        if best:
            try:
                register_model(str(best["experiment_id"]), project_id=project_id, loop_kind="task_final")
            except Exception:
                pass
        return transition(project_id, ProjectState.COMPLETED, "final eval done")

    return state
# AI Generated End
