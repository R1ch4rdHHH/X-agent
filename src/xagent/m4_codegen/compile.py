# AI Generated Start
"""M4: DSL → code bundle + validation."""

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
from jinja2 import Environment, FileSystemLoader

from xagent.m4_codegen.model_structure import write_bundle_artifacts
from xagent.m4_codegen.node_map import torch_ctor
from xagent.m12_security.ast_scan import scan_code
from xagent.shared.dsl_models import ArchitectureDSL

_TPL = Path(__file__).parent / "templates"
_CONTRACT_TRAIN = (
    Path(__file__).resolve().parents[1] / "models" / "train_scripts" / "train_zoo_contract.py"
)


def dry_run_available() -> bool:
    try:
        import torch  # noqa: F401

        return True
    except ImportError:
        return False


class CompileError(Exception):
    code = "COMPILE_ERROR"


def _format_params(params: dict[str, Any]) -> str:
    parts = []
    for k, v in params.items():
        if isinstance(v, bool):
            parts.append(f"{k}={v}")
        elif isinstance(v, str):
            parts.append(f"{k}={v!r}")
        else:
            parts.append(f"{k}={v}")
    return ", ".join(parts)


def _topo_order(dsl: ArchitectureDSL) -> list[str]:
    ids = dsl.node_ids()
    indeg = {i: 0 for i in ids}
    adj: dict[str, list[str]] = {i: [] for i in ids}
    for a, b in dsl.edges:
        adj[a].append(b)
        indeg[b] += 1
    q = [i for i in ids if indeg[i] == 0]
    order: list[str] = []
    while q:
        n = q.pop(0)
        order.append(n)
        for nb in adj[n]:
            indeg[nb] -= 1
            if indeg[nb] == 0:
                q.append(nb)
    if len(order) != len(ids):
        raise CompileError("DSL graph cycle")
    return order


def _build_forward_steps(dsl: ArchitectureDSL, order: list[str]) -> tuple[list[str], str, int]:
    id_to_node = {n.id: n for n in dsl.nodes}
    input_dim = 1
    if order:
        n0 = id_to_node[order[0]]
        if n0.params.type == "Linear" and "in_features" in n0.params.params:
            input_dim = int(n0.params.params["in_features"])
    steps: list[str] = []
    prev = "__input__"
    for nid in order:
        steps.append(f'self._cache["{nid}"] = self.{nid}(self._cache["{prev}"])')
        prev = nid
    return steps, order[-1], input_dim


def _render_model(dsl: ArchitectureDSL) -> tuple[str, int]:
    dsl.validate_dag()
    order = _topo_order(dsl)
    nodes = []
    for n in dsl.nodes:
        ctor = torch_ctor(n.params.type)
        nodes.append(
            {
                "id": n.id,
                "torch_expr": f"{ctor}({_format_params(n.params.params)})",
            }
        )
    steps, output_id, input_dim = _build_forward_steps(dsl, order)
    env = Environment(loader=FileSystemLoader(str(_TPL)), keep_trailing_newline=True)
    code = env.get_template("model.py.j2").render(
        nodes=nodes, forward_steps=steps, output_id=output_id
    )
    return code, input_dim


def _uses_contract_train(task_spec: dict[str, Any]) -> bool:
    pid = task_spec.get("project_id")
    if not pid:
        return False
    try:
        from xagent.m2_meta.manifest import _allows_tensor_manifest

        return _allows_tensor_manifest(str(pid))
    except Exception:
        return False


def _feature_input_dim(dsl: ArchitectureDSL, task_spec: dict[str, Any]) -> int:
    _, dsl_dim = _render_model(dsl)
    pid = task_spec.get("project_id")
    if not pid:
        return dsl_dim
    from xagent.m2_meta.manifest import load_manifest
    from xagent.shared.nn_input_dim import effective_input_dim

    return effective_input_dim(
        project_id=str(pid),
        task_spec=task_spec,
        manifest=load_manifest(str(pid)),
        dsl_entry_dim=dsl_dim,
        default=dsl_dim,
    )


def write_bundle_from_dsl(
    dsl: ArchitectureDSL,
    task_spec: dict[str, Any],
    output_dir: str,
) -> tuple[Path, int]:
    """Materialize model.py / train.py / metadata from DSL (overwrites model.py)."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    model_py, _ = _render_model(dsl)
    input_dim = _feature_input_dim(dsl, task_spec)
    env = Environment(loader=FileSystemLoader(str(_TPL)), keep_trailing_newline=True)
    (out / "model.py").write_text(model_py, encoding="utf-8")
    if _uses_contract_train(task_spec) and _CONTRACT_TRAIN.is_file():
        shutil.copy2(_CONTRACT_TRAIN, out / "train.py")
    else:
        train_py = env.get_template("train.py.j2").render(input_dim=input_dim)
        (out / "train.py").write_text(train_py, encoding="utf-8")
    (out / "task_spec.yaml").write_text(
        yaml.safe_dump(task_spec, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    (out / "requirements.txt").write_text("torch>=2.0\npyyaml>=6.0\n", encoding="utf-8")
    (out / "metadata.json").write_text(
        json.dumps({"dsl_name": dsl.name, "input_dim": input_dim}), encoding="utf-8"
    )
    return out, input_dim


def validate_bundle(
    out: Path,
    dsl: ArchitectureDSL,
    *,
    skip_dry_run: bool = False,
) -> str:
    """py_compile + AST scan + optional dry_run; preserves current model.py on disk."""
    for rel in ("model.py", "train.py"):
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
            timeout=30,
            env=env,
        )
        if proc.returncode != 0:
            raise CompileError(proc.stderr or proc.stdout or "dry_run failed")
        dry_stdout = proc.stdout or ""
    write_bundle_artifacts(out, dsl, dry_run_stdout=dry_stdout)
    return dry_stdout


def compile_and_validate(
    dsl: ArchitectureDSL,
    task_spec: dict[str, Any],
    output_dir: str,
    *,
    skip_dry_run: bool = False,
) -> str:
    pid = task_spec.get("project_id")
    if pid:
        from xagent.web.sessions import append_session_log

        append_session_log(str(pid), f"编译代码包: {Path(output_dir).name}")
    try:
        out, _ = write_bundle_from_dsl(dsl, task_spec, output_dir)
        validate_bundle(out, dsl, skip_dry_run=skip_dry_run)
        if pid:
            from xagent.web.sessions import append_session_log

            append_session_log(str(pid), f"代码包校验通过: {Path(output_dir).name}")
        return str(out.resolve())
    except CompileError as exc:
        if pid:
            from xagent.web.sessions import append_session_log

            append_session_log(str(pid), f"代码包编译/校验失败: {str(exc)[:500]}")
        raise
# AI Generated End
