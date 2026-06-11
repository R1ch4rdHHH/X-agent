# AI Generated Start
"""M8: training sandbox — subprocess execution + model_bundle (ADR-012)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from xagent.m8_sandbox.bundle import BundleIncompleteError, assemble_model_bundle
from xagent.m8_sandbox.stream_runner import run_streaming
from xagent.shared.config import load_config, project_root
from xagent.shared.paths import artifact_dir, project_dir
from xagent.shared.types import ExperimentArtifact, Task


_COST_RE = re.compile(r"eval/cost:\s*([\d.eE+-]+)")


def _dataset_path(project_id: str) -> Path:
    try:
        from xagent.dataset.runtime import resolve_data_path_for_executor

        return resolve_data_path_for_executor(project_id)
    except FileNotFoundError:
        pass
    uploads = project_dir(project_id) / "uploads"
    files = sorted(uploads.glob("*")) if uploads.exists() else []
    if not files:
        raise FileNotFoundError(f"no dataset for {project_id}")
    return files[0]


def _conda_env_python(env_name: str) -> Path | None:
    """Prefer env bin/python over `conda run` so stdout streams reliably to logs."""
    if not shutil.which("conda"):
        return None
    try:
        out = subprocess.run(
            [shutil.which("conda") or "conda", "info", "--base"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        base = Path(out.stdout.strip())
    except (subprocess.SubprocessError, OSError):
        return None
    py = base / "envs" / env_name / "bin" / "python"
    return py if py.is_file() else None


def _build_cmd(task: Task, task_spec: dict, data_path: Path, cfg: dict) -> list[str]:
    exec_cfg = cfg.get("execution") or {}
    env_name = exec_cfg.get("conda_env_name") or cfg.get("development", {}).get("conda_env_name", "gpt1")
    use_conda = (exec_cfg.get("sandbox_type") or "conda") == "conda"
    base: list[str]
    conda_py = _conda_env_python(env_name) if use_conda else None
    if conda_py is not None:
        base = [str(conda_py), "-u"]
    elif use_conda and shutil.which("conda"):
        base = ["conda", "run", "-n", env_name, "--no-capture-output", "python", "-u"]
    else:
        base = [sys.executable, "-u"]
    common = [
        "--project_id",
        task.project_id,
        "--experiment_id",
        task.experiment_id,
        "--data_path",
        str(data_path),
        "--task_spec",
        str(project_dir(task.project_id) / "task_spec.yaml"),
    ]
    if task.runner_type == "ml":
        runners_dir = project_root() / "src" / "xagent" / "runners"
        script = runners_dir / f"{task.ml_runner or 'train_xgboost'}.py"
        if not script.exists():
            raise FileNotFoundError(script)
        cmd = base + [str(script)] + common
        if task.ml_config_json:
            cmd += ["--config_json", json.dumps(task.ml_config_json)]
        return cmd
    bundle = Path(task.code_bundle_path or "")
    if not bundle.is_dir():
        raise FileNotFoundError(f"code_bundle missing: {bundle}")
    return base + ["train.py"] + common


def _parse_metrics(stdout: str, artifact_path: Path) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    m = _COST_RE.search(stdout)
    if m:
        cost = float(m.group(1))
        metrics["final_cost"] = cost
        metrics["primary_score"] = -cost
    mj = artifact_path / "metrics.json"
    if mj.exists():
        try:
            file_m = json.loads(mj.read_text(encoding="utf-8"))
            metrics.update(file_m)
        except json.JSONDecodeError:
            pass
    if "primary_score" not in metrics:
        metrics["primary_score"] = metrics.get("final_cost", 0.0)
    return metrics


def _classify_failure(stderr: str, returncode: int) -> str:
    blob = (stderr or "").lower()
    if "out of memory" in blob or "cuda oom" in blob:
        return "failed_oom"
    return "failed_error"


def execute_experiment(
    task: Task,
    task_spec: dict[str, Any],
    *,
    skip_gpu_check: bool | None = None,
) -> ExperimentArtifact:
    cfg = load_config()
    exec_cfg = cfg.get("execution") or {}
    timeout = int(exec_cfg.get("max_task_timeout_seconds", 3600))
    if skip_gpu_check is None:
        skip_gpu_check = os.environ.get("XAGENT_SKIP_GPU_CHECK", "").lower() in ("1", "true")

    art_root = artifact_dir(task.project_id, task.experiment_id)
    art_root.mkdir(parents=True, exist_ok=True)
    from xagent.m8_sandbox.code_snapshot import persist_experiment_code_snapshot

    persist_experiment_code_snapshot(
        art_root,
        task,
        dsl_yaml=task.dsl_yaml,
        phase="pre_train",
    )
    data_path = _dataset_path(task.project_id)
    spec_copy = art_root / "task_spec.yaml"
    if not spec_copy.exists():
        src = project_dir(task.project_id) / "task_spec.yaml"
        if src.exists():
            shutil.copy2(src, spec_copy)
    logs_path = art_root / "logs.txt"
    progress_path = art_root / "progress.json"
    t0 = time.time()
    env = os.environ.copy()
    env.setdefault("MKL_THREADING_LAYER", "GNU")
    env.setdefault("OMP_NUM_THREADS", "1")
    env["XAGENT_PROGRESS_FILE"] = str(progress_path)
    env["PYTHONUNBUFFERED"] = "1"
    src = str(project_root() / "src")
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    cmd = _build_cmd(task, task_spec, data_path, cfg)
    cwd = str(Path(task.code_bundle_path)) if task.runner_type == "nn" else str(project_root())
    from xagent.m4_codegen.model_structure import structure_log_header

    structure_header = structure_log_header(
        task.code_bundle_path if task.runner_type == "nn" else None,
        runner_type=task.runner_type or "nn",
    )
    proc = run_streaming(
        cmd,
        cwd=cwd,
        env=env,
        logs_path=logs_path,
        progress_path=progress_path,
        timeout=timeout,
        log_header=structure_header,
    )
    elapsed = time.time() - t0
    status = "succeeded" if proc.returncode == 0 else _classify_failure(proc.stderr, proc.returncode)
    if status == "succeeded":
        if task.runner_type == "nn" and task.code_bundle_path:
            bundle_p = Path(task.code_bundle_path)
            for name in ("model.pt", "model.pkl", "metrics.json"):
                src = bundle_p / name
                if src.exists():
                    shutil.copy2(src, art_root / name)
        else:
            for name in ("model.pt", "model.pkl", "metrics.json"):
                src = Path(cwd) / name
                if src.exists():
                    shutil.copy2(src, art_root / name)
    metrics = _parse_metrics(proc.stdout or "", art_root) if status == "succeeded" else {}
    model_path = None
    bundle_path = None
    if status == "succeeded":
        for name in ("model.pt", "model.pkl"):
            if (art_root / name).exists():
                model_path = str(art_root / name)
                break
        if model_path is None and task.runner_type == "nn":
            status = "failed_error"
        else:
            try:
                bundle_path = str(
                    assemble_model_bundle(
                        art_root,
                        experiment_id=task.experiment_id,
                        project_id=task.project_id,
                        runner_type=task.runner_type,
                        metrics=metrics,
                        task_spec_version=int(task_spec.get("version", 1)),
                        directive_id=task.directive_id,
                    )
                )
            except BundleIncompleteError:
                status = "failed_error"
    persist_experiment_code_snapshot(
        art_root,
        task,
        dsl_yaml=task.dsl_yaml,
        phase="post_train",
    )
    if status != "succeeded":
        try:
            from xagent.web.sessions import append_session_log

            err_tail = ""
            if logs_path.exists():
                lines = logs_path.read_text(encoding="utf-8", errors="replace").splitlines()
                err_tail = "\n".join(lines[-3:])
            if not err_tail:
                err_tail = (proc.stderr or "")[:200]
            append_session_log(
                task.project_id,
                f"实验 {task.experiment_id[:8]}… 训练失败 ({status}): {err_tail}",
            )
        except Exception:
            pass
    return ExperimentArtifact(
        experiment_id=task.experiment_id,
        metrics=metrics,
        model_path=model_path,
        logs_path=str(logs_path),
        gpu_peak_memory_mb=0.0,
        execution_time_sec=elapsed,
        status=status,
        artifact_dir=str(art_root),
        model_bundle_path=bundle_path,
    )
# AI Generated End
