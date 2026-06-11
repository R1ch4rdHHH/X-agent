# AI Generated Start
"""Compile catalog materialized bundle with optional LLM coding lane."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from xagent.models.deviation import DeviationExceeded, resolve_channel
from xagent.models.lineage import record_materialize
from xagent.models.materialize import catalog_template_available, materialize_bundle
from xagent.models.model_config import ModelConfig
from xagent.models.compile_bundle import validate_zoo_bundle


def materialize_and_validate(
    model_config: ModelConfig,
    task_spec: dict[str, Any],
    output_dir: str,
    *,
    project_id: str | None = None,
    skip_dry_run: bool = False,
    baseline: bool = False,
    llm_fn: Any = None,
    directive_id: int | None = None,
    parent_experiment_id: str | None = None,
) -> str:
    bundle = materialize_bundle(model_config, task_spec, output_dir, project_id=project_id)
    channel = resolve_channel(model_config, baseline=baseline)
    record_materialize(
        bundle,
        model_config,
        channel=channel,
        directive_id=directive_id,
        parent_experiment_id=parent_experiment_id,
    )

    use = str(model_config.use_starter)
    if channel == "code" or use in ("llm_patch", "llm_rewrite") or (model_config.coding_brief or "").strip():
        try:
            from xagent.shared.llm_coding.catalog_synth import synth_catalog_bundle

            synth_catalog_bundle(
                bundle,
                model_config,
                task_spec,
                project_id=project_id,
                baseline=baseline,
                llm_fn=llm_fn,
            )
        except DeviationExceeded as exc:
            from xagent.web.sessions import append_session_log

            if project_id:
                append_session_log(
                    project_id,
                    f"Catalog 编码偏离超限（on_exceed=reject）：{exc}",
                )
            raise
        from xagent.shared.llm_coding.catalog_coding import compile_catalog_with_coding

        return compile_catalog_with_coding(
            model_config,
            task_spec,
            bundle,
            project_id=project_id,
            skip_dry_run=skip_dry_run,
            baseline=baseline,
            llm_fn=llm_fn,
        )

    validate_zoo_bundle(Path(bundle), skip_dry_run=skip_dry_run)
    _run_contract_verifiers(bundle, task_spec, project_id, skip_dry_run=skip_dry_run)
    return bundle


def _run_contract_verifiers(
    bundle: str,
    task_spec: dict[str, Any],
    project_id: str | None,
    *,
    skip_dry_run: bool,
) -> None:
    from xagent.shared.llm_coding.contract_verifier import TaskContractVerifier
    from xagent.shared.llm_coding.types import RepairContext
    from xagent.shared.llm_coding.verifiers import QiniSanityVerifier

    ctx = RepairContext(bundle_dir=bundle, task_spec=task_spec, project_id=project_id)
    TaskContractVerifier().check(ctx)
    QiniSanityVerifier().check(ctx)


def should_use_catalog_v2(template_id: str) -> bool:
    from xagent.shared.config import load_config

    cfg = load_config().get("model_zoo") or {}
    if not bool(cfg.get("catalog_v2_enabled", True)):
        return False
    return catalog_template_available(template_id)


def prefer_catalog_over_legacy_spec(template_id: str) -> bool:
    """WS-G: when False, caller may use v1 compile_bundle even if catalog exists."""
    from xagent.shared.config import load_config

    cfg = load_config().get("model_zoo") or {}
    if not bool(cfg.get("catalog_v2_enabled", True)):
        return False
    if not catalog_template_available(template_id):
        return False
    return not bool(cfg.get("legacy_spec_fallback", True))
# AI Generated End
