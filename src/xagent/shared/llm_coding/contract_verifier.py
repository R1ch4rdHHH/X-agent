# AI Generated Start
"""L3 task contract checks for model bundles."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from xagent.shared.llm_coding.types import RepairContext
from xagent.shared.llm_coding.verifiers import VerifierError


def _load_bundle_configs(ctx: RepairContext) -> tuple[dict[str, Any], dict[str, Any]]:
    root = Path(ctx.bundle_dir)
    task_spec = dict(ctx.task_spec or {})
    ts_path = root / "task_spec.yaml"
    if ts_path.exists():
        task_spec = {**task_spec, **(yaml.safe_load(ts_path.read_text(encoding="utf-8")) or {})}
    mcfg: dict[str, Any] = {}
    mc_path = root / "model_config.yaml"
    if mc_path.exists():
        mcfg = yaml.safe_load(mc_path.read_text(encoding="utf-8")) or {}
    return task_spec, mcfg


def check_task_contract(ctx: RepairContext) -> None:
    """Raise VerifierError when uplift/Qini config cannot be satisfied."""
    task_spec, mcfg = _load_bundle_configs(ctx)
    evaluation = {**(task_spec.get("evaluation") or {}), **(mcfg.get("evaluation") or {})}
    causal = {**(task_spec.get("causal") or {}), **(mcfg.get("causal") or {})}
    cost_def = str(task_spec.get("cost_function_definition") or "")
    needs_uplift = bool(evaluation.get("uplift_score")) or "qini" in cost_def.lower()
    needs_2d = needs_uplift or bool(evaluation.get("y_true_layout"))

    if needs_2d:
        layout = evaluation.get("y_true_layout") or ["outcome", "treatment"]
        if len(layout) < 2:
            raise VerifierError("evaluation.y_true_layout 需要至少 outcome + treatment 两列")
        t_col = str(causal.get("treatment_column") or "treatment")
        if not t_col:
            raise VerifierError("uplift/Qini 评估需要 causal.treatment_column")
        if not causal.get("treatment_column") and not (task_spec.get("data") or {}).get("treatment_column"):
            raise VerifierError("uplift 评估需要 task_spec.causal.treatment_column 或 data.treatment_column")
        pid = ctx.project_id or str(task_spec.get("project_id") or "")
        if pid and needs_uplift:
            from xagent.dataset.contract_probe import probe_treatment_available

            probe = probe_treatment_available(pid, treatment_column=t_col)
            if not probe.get("ok"):
                raise VerifierError(str(probe.get("reason") or "shard 缺少 treatment"))


class TaskContractVerifier:
    def check(self, ctx: RepairContext) -> None:
        check_task_contract(ctx)
# AI Generated End
