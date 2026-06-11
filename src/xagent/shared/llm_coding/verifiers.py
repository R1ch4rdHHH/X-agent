# AI Generated Start
"""Verification steps for repair loops."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Protocol

from xagent.m4_codegen.compile import CompileError
from xagent.shared.dsl_models import ArchitectureDSL
from xagent.shared.llm_coding.types import RepairContext


class VerifierError(Exception):
    pass


class Verifier(Protocol):
    def check(self, ctx: RepairContext) -> None: ...


class BundleCompileVerifier:
    """validate_bundle for Jinja-generated code bundles."""

    def __init__(self, dsl: ArchitectureDSL, *, skip_dry_run: bool = False) -> None:
        self.dsl = dsl
        self.skip_dry_run = skip_dry_run

    def check(self, ctx: RepairContext) -> None:
        from xagent.m4_codegen.compile import validate_bundle

        try:
            validate_bundle(
                Path(ctx.bundle_dir), self.dsl, skip_dry_run=self.skip_dry_run
            )
        except CompileError as exc:
            raise VerifierError(str(exc)) from exc


class ZooBundleVerifier:
    """validate_zoo_bundle for Model Zoo bundles."""

    def __init__(self, *, skip_dry_run: bool = False) -> None:
        self.skip_dry_run = skip_dry_run

    def check(self, ctx: RepairContext) -> None:
        from xagent.models.compile_bundle import validate_zoo_bundle

        try:
            validate_zoo_bundle(Path(ctx.bundle_dir), skip_dry_run=self.skip_dry_run)
        except CompileError as exc:
            raise VerifierError(str(exc)) from exc


class TrainSmokeVerifier:
    """Optional short train.py smoke run after compile validates."""

    def __init__(self, *, timeout_sec: int = 45) -> None:
        self.timeout_sec = max(int(timeout_sec), 5)

    def check(self, ctx: RepairContext) -> None:
        root = Path(ctx.bundle_dir)
        train_py = root / "train.py"
        if not train_py.exists():
            return
        env = os.environ.copy()
        env.setdefault("MKL_THREADING_LAYER", "GNU")
        env.setdefault("OMP_NUM_THREADS", "1")
        proc = subprocess.run(
            [sys.executable, "train.py", "--dry_run"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=self.timeout_sec,
            env=env,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "train smoke failed").strip()
            raise VerifierError(err[:2000])


class QiniSanityVerifier:
    """Detect uplift metrics that would always return 0 (missing treatment / 1D y_true)."""

    def check(self, ctx: RepairContext) -> None:
        from xagent.shared.config import load_config

        cfg = load_config().get("model_coding") or {}
        if not bool(cfg.get("qini_sanity_enabled", True)):
            return
        import yaml

        root = Path(ctx.bundle_dir)
        mcfg: dict = {}
        mc_path = root / "model_config.yaml"
        if mc_path.exists():
            mcfg = yaml.safe_load(mc_path.read_text(encoding="utf-8")) or {}
        task_spec = dict(ctx.task_spec or {})
        ts_path = root / "task_spec.yaml"
        if ts_path.exists():
            task_spec = {**task_spec, **(yaml.safe_load(ts_path.read_text(encoding="utf-8")) or {})}
        evaluation = {**(task_spec.get("evaluation") or {}), **(mcfg.get("evaluation") or {})}
        cost_def = str(task_spec.get("cost_function_definition") or "")
        needs = bool(evaluation.get("uplift_score")) or "qini" in cost_def.lower()
        if not needs:
            return
        pid = ctx.project_id or str(task_spec.get("project_id") or "")
        if pid:
            from xagent.dataset.contract_probe import probe_treatment_available

            probe = probe_treatment_available(
                pid,
                treatment_column=str((mcfg.get("causal") or {}).get("treatment_column") or "treatment"),
            )
            if not probe.get("ok"):
                raise VerifierError(str(probe.get("reason") or "treatment unavailable for Qini"))
# AI Generated End
