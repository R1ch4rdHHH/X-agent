# AI Generated Start
"""Agent Loop: Proposer (M6) → Modifier (M3+M4) → Executor (M7+M8) → Reflector (M5a)."""

from __future__ import annotations

import json
import time
import yaml
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from xagent.m1_task.task_spec import load_task_spec
from xagent.m3_search.architectures import dsl_to_yaml, generate_architectures
from xagent.m6_loop.reader_hints import load_external_hints
from xagent.m4_codegen.compile import compile_and_validate
from xagent.m4_codegen.compile import CompileError
from xagent.m5_reflection.insights import (
    generate_modeling_insights,
    get_modifier_insights,
    reflect_on_round,
    should_reflect_pre,
)
from xagent.m6_loop.directive import SearchBudgetExhausted, get_next_directive
from xagent.m6_loop.loop_state import record_round_outcome
from xagent.m6_loop.mock_executor import mock_execute_nn
from xagent.m6_loop.search_rounds import append_round, last_round_summary, next_round_id
from xagent.m7_dispatch.runner import enqueue_and_run, use_mock_executor
from xagent.m3_search.architectures import _template_mlp
from xagent.m2_meta.manifest import load_manifest
from xagent.shared.config import load_config
from xagent.shared.paths import project_dir
from xagent.shared.stores import ExperimentStore
from xagent.shared.stores.experiment_store import TERMINAL
from xagent.shared.types import SearchRoundResult

PhaseCallback = Callable[[str, str], None]


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _phase(cb: PhaseCallback | None, phase: str, label: str) -> None:
    if cb:
        cb(phase, label)


def _wait_for_experiments(
    project_id: str,
    experiment_ids: list[str],
    *,
    timeout_sec: float = 3600,
    poll_sec: float = 1.0,
) -> None:
    if not experiment_ids:
        return
    store = ExperimentStore()
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        df = store.get_experiments(project_id)
        if df.empty:
            time.sleep(poll_sec)
            continue
        subset = df[df["experiment_id"].isin(experiment_ids)]
        if len(subset) < len(experiment_ids):
            time.sleep(poll_sec)
            continue
        if all(str(s) in TERMINAL for s in subset["status"].fillna("")):
            return
        time.sleep(poll_sec)


def _patch_experiment_lineage(
    project_id: str,
    experiment_id: str,
    *,
    round_id: int,
    parent_experiment_id: str | None,
    directive_id: int | None,
) -> None:
    store = ExperimentStore()
    params = {
        "round_id": round_id,
        "parent_experiment_id": parent_experiment_id,
    }
    fields: dict[str, Any] = {
        "round_id": round_id,
        "parent_experiment_id": parent_experiment_id,
        "params_json": params,
    }
    if directive_id is not None:
        fields["directive_id"] = directive_id
    try:
        store.update_experiment_status(project_id, experiment_id, **fields)
    except KeyError:
        pass


def _best_score_in_round(project_id: str, experiment_ids: list[str]) -> float | None:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty or not experiment_ids:
        return None
    sub = df[df["experiment_id"].isin(experiment_ids) & (df["status"] == "succeeded")]
    if sub.empty or not sub["primary_score"].notna().any():
        return None
    return float(sub["primary_score"].max())


def _round_status(project_id: str, experiment_ids: list[str]) -> str:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty or not experiment_ids:
        return "failed"
    sub = df[df["experiment_id"].isin(experiment_ids)]
    if sub.empty:
        return "failed"
    if (sub["status"] == "succeeded").any():
        return "succeeded"
    if all(str(s) in TERMINAL for s in sub["status"].fillna("")):
        return "failed"
    return "running"


# AI Generated Start
def _resolve_input_dim(project_id: str, task_spec: dict[str, Any], manifest: dict[str, Any]) -> int:
    from xagent.shared.nn_input_dim import resolve_nn_input_dim

    return resolve_nn_input_dim(project_id, task_spec, manifest, default=8)


# AI Generated End


def _persist_round_artifacts(
    project_id: str,
    round_id: int,
    directive: Any,
    dsl_list: list[Any],
) -> None:
    root = project_dir(project_id) / "rounds" / str(round_id)
    root.mkdir(parents=True, exist_ok=True)
    (root / "proposal.json").write_text(
        json.dumps(
            asdict(directive) if hasattr(directive, "__dataclass_fields__") else dict(directive),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    arch_yaml = "\n---\n".join(dsl_to_yaml(d) for d in dsl_list)
    (root / "architectures.yaml").write_text(arch_yaml, encoding="utf-8")


def _persist_zoo_round_artifacts(
    project_id: str,
    round_id: int,
    directive: Any,
    spec_list: list[Any],
) -> None:
    from xagent.models.zoo_search import spec_to_yaml

    def _item_yaml(s: Any) -> str:
        if hasattr(s, "to_dict") and getattr(s, "api_version", None) == "model_config/v1":
            return yaml.safe_dump(s.to_dict(), allow_unicode=True, sort_keys=False)
        return spec_to_yaml(s)

    root = project_dir(project_id) / "rounds" / str(round_id)
    root.mkdir(parents=True, exist_ok=True)
    (root / "proposal.json").write_text(
        json.dumps(
            asdict(directive) if hasattr(directive, "__dataclass_fields__") else dict(directive),
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    arch_yaml = "\n---\n".join(_item_yaml(s) for s in spec_list)
    (root / "model_specs.yaml").write_text(arch_yaml, encoding="utf-8")


def _compile_zoo_with_retry(
    spec: Any,
    task_spec: dict,
    bundle_dir: str,
    project_id: str,
    input_dim: int,
    *,
    directive: Any | None = None,
    llm_fn: Callable[..., str] | None = None,
    phase_callback: PhaseCallback | None = None,
) -> Any:
    from xagent.m4_codegen.code_repair import CompileRepairExhausted, code_repair_config, should_use_llm_repair
    from xagent.m4_codegen.compile import dry_run_available
    from xagent.models.compile_bundle import compile_model_spec_with_repair
    from xagent.models.zoo_search import generate_model_specs
    from xagent.shared.nn_output import infer_nn_output_dim
    from xagent.web.sessions import append_session_log

    out_dim = infer_nn_output_dim(task_spec, project_id)
    skip_dry = not dry_run_available()
    cfg = code_repair_config()
    current = spec

    if cfg["enabled"]:
        max_stage = int(cfg["max_stage_retries"])
        last_exc: Exception | None = None
        for stage_idx in range(max_stage + 1):
            if stage_idx > 0:
                _phase(phase_callback, "modify", "Modifier：Zoo 编译失败，重新生成 ModelSpec")
                append_session_log(
                    project_id,
                    f"Model Zoo 编译修复已达上限，重新生成 ModelSpec（第 {stage_idx} 次）",
                )
                if directive is None:
                    break
                regen = generate_model_specs(
                    project_id,
                    directive,
                    task_spec,
                    input_dim=input_dim,
                    out_dim=out_dim,
                )
                if regen:
                    current = regen[0]
            try:
                compile_model_spec_with_repair(
                    current,
                    task_spec,
                    bundle_dir,
                    project_id=project_id,
                    input_dim=input_dim,
                    skip_dry_run=skip_dry,
                    llm_fn=llm_fn,
                )
                return current
            except CompileRepairExhausted as exc:
                last_exc = exc
                if stage_idx >= max_stage:
                    break
        msg = str(last_exc) if last_exc else "zoo compile repair exhausted"
        append_session_log(project_id, f"Model Zoo 编译失败：{msg[:500]}")
        raise CompileRepairExhausted(msg) from last_exc

    from xagent.models.compile_bundle import compile_model_spec

    compile_model_spec(
        current,
        task_spec,
        bundle_dir,
        skip_dry_run=skip_dry,
        project_id=project_id,
        input_dim=input_dim,
    )
    return current


def _compile_catalog_with_retry(
    model_config: Any,
    task_spec: dict,
    bundle_dir: str,
    project_id: str,
    *,
    baseline: bool = False,
    llm_fn: Callable[..., str] | None = None,
    phase_callback: PhaseCallback | None = None,
) -> Any:
    from xagent.m4_codegen.code_repair import CompileRepairExhausted, code_repair_config
    from xagent.m4_codegen.compile import dry_run_available
    from xagent.models.compile_catalog import materialize_and_validate
    from xagent.models.model_config import ModelConfig
    from xagent.web.sessions import append_session_log

    skip_dry = not dry_run_available()
    cfg = code_repair_config()
    mc = model_config if isinstance(model_config, ModelConfig) else ModelConfig.from_dict(model_config)

    try:
        materialize_and_validate(
            mc,
            task_spec,
            bundle_dir,
            project_id=project_id,
            skip_dry_run=skip_dry,
            baseline=baseline,
            llm_fn=llm_fn,
        )
        return mc
    except CompileRepairExhausted as exc:
        append_session_log(project_id, f"Catalog 编码/编译失败：{str(exc)[:500]}")
        raise
    except Exception as exc:
        from xagent.models.deviation import DeviationExceeded

        if isinstance(exc, DeviationExceeded):
            append_session_log(
                project_id,
                f"Catalog 偏离配额拒绝（on_exceed=reject）：{exc}",
            )
        raise


def _is_model_config(candidate: Any) -> bool:
    from xagent.models.model_config import ModelConfig

    if isinstance(candidate, ModelConfig):
        return True
    return isinstance(candidate, dict) and candidate.get("api_version") == "model_config/v1"


def _compile_with_retry(
    dsl: Any,
    task_spec: dict,
    bundle_dir: str,
    project_id: str,
    input_dim: int,
    *,
    directive: Any | None = None,
    llm_fn: Callable[..., str] | None = None,
    phase_callback: PhaseCallback | None = None,
) -> Any:
    from xagent.m4_codegen.compile import dry_run_available
    from xagent.m4_codegen.code_repair import (
        CompileRepairExhausted,
        code_repair_config,
        compile_and_validate_with_repair,
        should_use_llm_repair,
    )
    from xagent.m3_search.architectures import _fallback_from_directive, _template_mlp
    from xagent.shared.nn_output import infer_nn_output_dim
    from xagent.web.sessions import append_session_log

    out_dim = infer_nn_output_dim(task_spec, project_id)
    skip_dry = not dry_run_available()
    cfg = code_repair_config()
    current_dsl = dsl

    if cfg["enabled"] and should_use_llm_repair():
        max_stage = int(cfg["max_stage_retries"])
        last_exc: Exception | None = None
        for stage_idx in range(max_stage + 1):
            if stage_idx > 0:
                _phase(phase_callback, "modify", "Modifier：代码修复失败，重新生成架构（LLM）")
                append_session_log(
                    project_id,
                    f"模型代码修复已达上限，重新执行 Modifier 阶段（第 {stage_idx} 次）",
                )
                if directive is None:
                    break
                regen = generate_architectures(
                    directive,
                    project_id=project_id,
                    llm_fn=llm_fn,
                )
                if regen:
                    from xagent.m3_search.architectures import _ensure_output_dim

                    current_dsl = regen[0]
                    if out_dim > 1:
                        current_dsl = _ensure_output_dim(current_dsl, out_dim)
            try:
                compile_and_validate_with_repair(
                    current_dsl,
                    task_spec,
                    bundle_dir,
                    project_id=project_id,
                    skip_dry_run=skip_dry,
                    llm_fn=llm_fn,
                )
                return current_dsl
            except CompileRepairExhausted as exc:
                last_exc = exc
                if stage_idx >= max_stage:
                    break
        msg = str(last_exc) if last_exc else "compile repair exhausted"
        append_session_log(project_id, f"模型代码生成失败（已 LLM 修复与阶段重试）：{msg[:500]}")
        raise CompileRepairExhausted(msg) from last_exc

    try:
        compile_and_validate(dsl, task_spec, bundle_dir, skip_dry_run=skip_dry)
        return dsl
    except (CompileError, Exception):
        if directive is not None:
            fallback = _fallback_from_directive(directive, input_dim, output_dim=out_dim)
        else:
            fallback = _template_mlp(input_dim, name=f"{dsl.name}_fallback", output_dim=out_dim)
        compile_and_validate(fallback, task_spec, bundle_dir, skip_dry_run=skip_dry)
        return fallback


def run_one_round(
    project_id: str,
    *,
    wait_for_training: bool = True,
    llm_fn: Callable[..., str] | None = None,
    skip_gpu_check: bool | None = None,
    phase_callback: PhaseCallback | None = None,
) -> SearchRoundResult:
    cfg = load_config()
    search_cfg = cfg.get("search") or {}
    reflect_after = bool(search_cfg.get("reflect_after_each_round", True))
    round_id = next_round_id(project_id)
    started = _utc_iso()
    insight_ids: list[str] = []

    if should_reflect_pre(project_id):
        _phase(phase_callback, "reflect", "Reflector：周期性反思")
        generate_modeling_insights(project_id, llm_fn=llm_fn)

    _phase(phase_callback, "propose", "Proposer：生成搜索方向")
    directive = get_next_directive(project_id, llm_fn=llm_fn)
    parent_id = directive.parent_experiment_id or directive.base_experiment
    if not directive.proposal_brief:
        directive.proposal_brief = directive.rationale[:200] if directive.rationale else "内层搜索"

    _phase(phase_callback, "modify", "Modifier：生成并编译架构")
    modifier_ctx = get_modifier_insights(project_id)
    last_summary = last_round_summary(project_id)
    from xagent.models.registry import prefer_zoo_over_dsl
    from xagent.shared.nn_output import infer_nn_output_dim

    use_zoo = prefer_zoo_over_dsl()
    # AI Generated Start
    from xagent.m2_meta.manifest import ensure_manifest_for_project

    task_spec = load_task_spec(project_id) or {}
    from xagent.m2_meta.baselines import load_plan

    manifest = load_plan(project_id) or ensure_manifest_for_project(project_id) or load_manifest(project_id) or {}
    input_dim = _resolve_input_dim(project_id, task_spec, manifest)
    # AI Generated End
    out_dim = infer_nn_output_dim(task_spec, project_id)

    if use_zoo:
        from xagent.models.experiment_planner import PlanMode, plan_experiment_configs
        from xagent.models.zoo_search import generate_model_specs, spec_to_yaml
        from xagent.models.model_config import ModelConfig

        spec_list = plan_experiment_configs(
            project_id,
            task_spec,
            directive,
            input_dim=input_dim,
            out_dim=out_dim,
            plan_mode=PlanMode.SEARCH,
        )
        _persist_zoo_round_artifacts(project_id, round_id, directive, spec_list)
        candidates = spec_list
    else:
        dsl_list = generate_architectures(
            directive,
            project_id=project_id,
            llm_fn=llm_fn,
            retrieved_insights=modifier_ctx.get("retrieved_insights"),
            last_round_summary=last_summary,
            reader_hints=load_external_hints(project_id),
        )
        _persist_round_artifacts(project_id, round_id, directive, dsl_list)
        candidates = dsl_list

    experiment_ids: list[str] = []
    exec_params = {"round_id": round_id, "parent_experiment_id": parent_id}

    _phase(phase_callback, "execute", "Executor：启动训练")
    training_hp = dict(directive.hyperparams or {})
    for item in candidates:
        bundle_dir = str(project_dir(project_id) / "code_bundle" / item.name)
        bundle_path = Path(bundle_dir)
        bundle_path.mkdir(parents=True, exist_ok=True)
        (bundle_path / "training_hyperparams.json").write_text(
            json.dumps(training_hp, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if use_zoo:
            from xagent.models.zoo_search import spec_to_yaml

            if _is_model_config(item):
                name = item.name if hasattr(item, "name") else item.get("name", "zoo")
                spec_ok = _compile_catalog_with_retry(
                    item,
                    task_spec,
                    bundle_dir,
                    project_id,
                    llm_fn=llm_fn,
                    phase_callback=phase_callback,
                )
                artifact_yaml = yaml.safe_dump(
                    spec_ok.to_dict() if hasattr(spec_ok, "to_dict") else dict(spec_ok),
                    allow_unicode=True,
                    sort_keys=False,
                )
            else:
                spec_ok = _compile_zoo_with_retry(
                    item,
                    task_spec,
                    bundle_dir,
                    project_id,
                    input_dim,
                    directive=directive,
                    llm_fn=llm_fn,
                    phase_callback=phase_callback,
                )
                artifact_yaml = spec_to_yaml(spec_ok)
        else:
            dsl_fixed = item
            if out_dim > 1:
                from xagent.m3_search.architectures import _ensure_output_dim

                dsl_fixed = _ensure_output_dim(item, out_dim)
            spec_ok = _compile_with_retry(
                dsl_fixed,
                task_spec,
                bundle_dir,
                project_id,
                input_dim,
                directive=directive,
                llm_fn=llm_fn,
                phase_callback=phase_callback,
            )
            artifact_yaml = dsl_to_yaml(spec_ok)
        if use_mock_executor():
            eid = mock_execute_nn(
                project_id,
                code_bundle_path=bundle_dir,
                dsl_yaml=artifact_yaml,
                directive_id=directive.directive_id,
                params_json=exec_params,
            )
        else:
            eid, _ = enqueue_and_run(
                project_id,
                runner_type="nn",
                code_bundle_path=bundle_dir,
                dsl_yaml=artifact_yaml,
                directive_id=directive.directive_id,
                skip_gpu_check=skip_gpu_check,
                params_json=dict(exec_params),
            )
        _patch_experiment_lineage(
            project_id,
            eid,
            round_id=round_id,
            parent_experiment_id=parent_id,
            directive_id=directive.directive_id,
        )
        experiment_ids.append(eid)

    if wait_for_training:
        _phase(phase_callback, "training", "训练子进程运行中")
        timeout = float((cfg.get("execution") or {}).get("max_task_timeout_seconds", 3600))
        _wait_for_experiments(project_id, experiment_ids, timeout_sec=timeout)

    round_summary = ""
    if reflect_after and experiment_ids:
        _phase(phase_callback, "reflect", "Reflector：本轮反思")
        texts, ids = reflect_on_round(
            project_id,
            round_id,
            experiment_ids,
            proposal_brief=directive.proposal_brief,
            parent_experiment_id=parent_id,
            llm_fn=llm_fn,
        )
        insight_ids = ids
        round_summary = "; ".join(texts) if texts else ""

    best = _best_score_in_round(project_id, experiment_ids)
    status = _round_status(project_id, experiment_ids)
    store = ExperimentStore()
    snap = store.rebuild_m6a_state(project_id, budget_total=int(search_cfg.get("budget_total", 50)))

    record_round_outcome(
        project_id,
        best_score_in_round=best,
        round_id=round_id,
        budget_used=int(snap.get("budget_used") or 0),
    )

    record = {
        "round_id": round_id,
        "directive_id": directive.directive_id,
        "started_at": started,
        "finished_at": _utc_iso(),
        "proposal_brief": directive.proposal_brief,
        "action": directive.action,
        "experiment_ids": experiment_ids,
        "parent_experiment_id": parent_id,
        "insight_ids": insight_ids,
        "round_summary": round_summary,
        "best_score_in_round": best,
        "status": status,
    }
    append_round(project_id, record)

    return SearchRoundResult(
        round_id=round_id,
        directive_id=directive.directive_id,
        action=directive.action,
        proposal_brief=directive.proposal_brief,
        experiment_ids=experiment_ids,
        parent_experiment_id=parent_id,
        insight_ids=insight_ids,
        round_summary=round_summary,
        best_score_in_round=best,
        status=status,
    )


def run_until_budget(
    project_id: str,
    *,
    max_rounds: int | None = None,
    wait_for_training: bool = True,
    llm_fn: Callable[..., str] | None = None,
    skip_gpu_check: bool | None = None,
    phase_callback: PhaseCallback | None = None,
    should_cancel: Callable[[], bool] | None = None,
    job_id: str | None = None,
) -> list[SearchRoundResult]:
    cfg = load_config()
    stagnation_limit = int((cfg.get("search") or {}).get("stagnation_rounds", 10))
    results: list[SearchRoundResult] = []
    n = 0
    while True:
        if should_cancel and should_cancel():
            break
        if max_rounds is not None and n >= max_rounds:
            break
        try:
            r = run_one_round(
                project_id,
                wait_for_training=wait_for_training,
                llm_fn=llm_fn,
                skip_gpu_check=skip_gpu_check,
                phase_callback=phase_callback,
            )
        except SearchBudgetExhausted:
            break
        results.append(r)
        n += 1
        from xagent.web.round_review import clear_round_review_checkpoint, maybe_pause_after_round, open_round_review_checkpoint

        loop_payload = {
            "round_id": r.round_id,
            "proposal_brief": r.proposal_brief,
            "round_summary": r.round_summary,
            "experiment_ids": r.experiment_ids,
        }
        # AI Generated Start
        if max_rounds is None or max_rounds <= 1:
            if not maybe_pause_after_round(
                project_id,
                loop_payload,
                max_rounds=max_rounds,
                rounds_completed=n,
                job_id=job_id,
                should_cancel=should_cancel,
            ):
                break
        else:
            # Auto-search rounds run unattended; only open review checkpoint after the full batch.
            clear_round_review_checkpoint(project_id)
        # AI Generated End
        from xagent.m11_workflow.engine import should_task_review
        from xagent.m6_loop.loop_state import get_stagnation_rounds

        if should_task_review(project_id):
            break
        if get_stagnation_rounds(project_id) >= stagnation_limit:
            break
    # AI Generated Start
    if max_rounds is not None and max_rounds > 1 and results:
        last = results[-1]
        open_round_review_checkpoint(
            project_id,
            round_id=str(last.round_id),
            proposal_brief=str(last.proposal_brief or ""),
            round_summary=str(last.round_summary or ""),
            experiment_ids=list(last.experiment_ids or []),
            remaining_rounds=0,
            is_last_round=True,
            job_id=job_id,
        )
    # AI Generated End
    return results
# AI Generated End
