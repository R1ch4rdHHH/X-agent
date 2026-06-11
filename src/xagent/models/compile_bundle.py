# AI Generated Start
"""Compile ModelSpec → code_bundle."""

from __future__ import annotations

import json
import os
import py_compile
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from xagent.m4_codegen.compile import CompileError, dry_run_available
from xagent.m12_security.ast_scan import scan_code
from xagent.models.spec import ModelSpec

_PKG = Path(__file__).resolve().parent
_TRAIN_SCRIPTS = _PKG / "train_scripts"

_CAUSAL_TEMPLATES = frozenset(
    {"dragonnet_v1", "tarnet_v1", "cfrnet_v1", "slearner_v1", "tlearner_v1"}
)
_GENERATIVE_TEMPLATES = frozenset({"vae_tabular_v1"})

_MODEL_PY = '''# AI Generated Start
import torch
import torch.nn as nn
import yaml
from pathlib import Path
from zoo_modules import build_model

class GeneratedModel(nn.Module):
    def __init__(self):
        super().__init__()
        spec = yaml.safe_load(Path("model_spec.yaml").read_text(encoding="utf-8"))
        self._input_dim = int(spec.get("input", {}).get("dim", 8))
        self._out_dim = int(spec.get("input", {}).get("out_dim", 1))
        self._spec = spec
        self._net = build_model(spec, self._input_dim, self._out_dim)

    def forward(self, x, t=None):
        out = self._net(x, t=t)
        if isinstance(out, dict):
            for key in ("logits", "outcome", "pred", "y", "y_hat", "mu1", "y1", "pi", "mu0"):
                val = out.get(key)
                if isinstance(val, torch.Tensor):
                    return val
            for val in out.values():
                if isinstance(val, torch.Tensor):
                    return val
        return out
# AI Generated End
'''


def _train_script_for(spec: ModelSpec, task_spec: dict[str, Any] | None = None) -> str:
    project_id = str((task_spec or {}).get("project_id") or "")
    if project_id:
        try:
            from xagent.dataset.runtime import contract_kind

            if contract_kind(project_id) in ("pt_shards_mmoe", "custom"):
                return "train_zoo_contract.py"
        except Exception:
            pass
    tid = spec.template_id
    if tid in _GENERATIVE_TEMPLATES:
        return "train_zoo_vae.py"
    if tid in _CAUSAL_TEMPLATES:
        return "train_zoo_causal.py"
    return "train_zoo_discriminative.py"


def _write_bundle_files(out: Path, spec: ModelSpec, task_spec: dict[str, Any]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_PKG / "zoo_modules.py", out / "zoo_modules.py")
    (out / "model.py").write_text(_MODEL_PY, encoding="utf-8")
    spec_dict = spec.model_dump(mode="json")
    (out / "model_spec.yaml").write_text(
        yaml.safe_dump(spec_dict, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    (out / "task_spec.yaml").write_text(
        yaml.safe_dump(task_spec, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    train_name = _train_script_for(spec, task_spec)
    shutil.copy2(_TRAIN_SCRIPTS / train_name, out / "train.py")
    (out / "requirements.txt").write_text("torch>=2.0\npyyaml>=6.0\npandas>=2.0\nscikit-learn>=1.3\n", encoding="utf-8")
    in_dim = int((spec_dict.get("input") or {}).get("dim", 8))
    (out / "metadata.json").write_text(
        json.dumps(
            {"template_id": spec.template_id, "name": spec.name, "input_dim": in_dim},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def validate_zoo_bundle(out: Path, *, skip_dry_run: bool = False) -> str:
    for rel in ("model.py", "train.py", "zoo_modules.py"):
        py_compile.compile(str(out / rel), doraise=True)
        violations = scan_code(str(out / rel))
        if violations:
            raise CompileError(f"AST_SECURITY_VIOLATION: {violations}")
    dry_stdout = ""
    if not skip_dry_run and not dry_run_available():
        skip_dry_run = True
    if not skip_dry_run:
        env = os.environ.copy()
        env.setdefault("MKL_THREADING_LAYER", "GNU")
        env.setdefault("OMP_NUM_THREADS", "1")
        proc = subprocess.run(
            [sys.executable, "train.py", "--dry_run"],
            cwd=str(out),
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
        )
        if proc.returncode != 0:
            raise CompileError(proc.stderr or proc.stdout or "dry_run failed")
        dry_stdout = proc.stdout or ""
    return dry_stdout


def _spec_with_project_input_dim(
    spec: ModelSpec,
    task_spec: dict[str, Any],
    project_id: str | None,
    *,
    input_dim: int | None = None,
) -> ModelSpec:
    pid = project_id or str(task_spec.get("project_id") or "")
    if not pid:
        return spec
    from xagent.m2_meta.manifest import load_manifest
    from xagent.shared.nn_input_dim import effective_input_dim

    spec_dim = int((spec.input or {}).get("dim") or 0) or None
    dim = effective_input_dim(
        project_id=pid,
        task_spec=task_spec,
        manifest=load_manifest(pid),
        upstream_dim=input_dim,
        spec_input_dim=spec_dim,
    )
    if spec_dim == dim:
        return spec
    return spec.model_copy(deep=True, update={"input": {**(spec.input or {}), "dim": dim}})


def compile_model_spec(
    spec: ModelSpec,
    task_spec: dict[str, Any],
    output_dir: str,
    *,
    skip_dry_run: bool = False,
    project_id: str | None = None,
    input_dim: int | None = None,
) -> str:
    spec = _spec_with_project_input_dim(spec, task_spec, project_id, input_dim=input_dim)
    out = Path(output_dir)
    _write_bundle_files(out, spec, task_spec)
    validate_zoo_bundle(out, skip_dry_run=skip_dry_run)
    return str(out.resolve())


def compile_model_spec_with_repair(
    spec: ModelSpec,
    task_spec: dict[str, Any],
    output_dir: str,
    *,
    project_id: str | None = None,
    input_dim: int | None = None,
    skip_dry_run: bool = False,
    llm_fn: Any = None,
) -> str:
    from xagent.m4_codegen.code_repair import code_repair_config
    from xagent.shared.llm_coding.repair import repair_zoo_bundle

    spec = _spec_with_project_input_dim(spec, task_spec, project_id, input_dim=input_dim)
    cfg = code_repair_config()
    out = Path(output_dir)
    _write_bundle_files(out, spec, task_spec)
    if project_id:
        from xagent.web.sessions import append_session_log

        append_session_log(project_id, "Model Zoo bundle 已生成，开始校验")
    return repair_zoo_bundle(
        out,
        task_spec,
        project_id=project_id,
        skip_dry_run=skip_dry_run,
        max_llm_repairs=int(cfg.get("max_llm_repairs", 3)),
        llm_fn=llm_fn,
    )
# AI Generated End
