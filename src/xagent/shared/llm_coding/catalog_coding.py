# AI Generated Start
"""LLM coding lane for catalog materialized bundles."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from xagent.models.model_config import ModelConfig
from xagent.models.compile_bundle import validate_zoo_bundle
from xagent.shared.llm_coding.contract_verifier import TaskContractVerifier
from xagent.shared.llm_coding.repair import RepairRunner, model_py_repair_recipe, repair_policy_from_config
from xagent.shared.llm_coding.types import RepairContext, RepairPolicy
from xagent.shared.llm_coding.verifiers import QiniSanityVerifier, ZooBundleVerifier


def compile_catalog_with_coding(
    model_config: ModelConfig,
    task_spec: dict[str, Any],
    bundle_dir: str,
    *,
    project_id: str | None = None,
    skip_dry_run: bool = False,
    baseline: bool = False,
    llm_fn: Any = None,
) -> str:
    from xagent.m4_codegen.code_repair import code_repair_config

    cfg = code_repair_config()
    verifiers = [
        TaskContractVerifier(),
        QiniSanityVerifier(),
        ZooBundleVerifier(skip_dry_run=skip_dry_run),
    ]
    if not cfg.get("enabled"):
        for v in verifiers:
            v.check(RepairContext(bundle_dir=bundle_dir, task_spec=task_spec, project_id=project_id))
        return str(Path(bundle_dir).resolve())

    runner = RepairRunner()
    pol = repair_policy_from_config()
    editable = set(pol.editable_paths) | {"train.py"}
    pol = RepairPolicy(enabled=pol.enabled, max_attempts=pol.max_attempts, editable_paths=frozenset(editable))
    recipe = model_py_repair_recipe(verifiers=verifiers)
    ctx = RepairContext(
        bundle_dir=bundle_dir,
        task_spec=task_spec,
        project_id=project_id,
        extra={"model_config": model_config.to_dict(), "baseline": baseline},
    )
    return runner.repair_until_valid(recipe, ctx, pol, llm_fn=llm_fn)
# AI Generated End
