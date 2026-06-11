# AI Generated Start
"""Assemble model_bundle/ per ADR-012."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.shared.config import project_root


class BundleIncompleteError(Exception):
    code = "BUNDLE_INCOMPLETE"


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pip_freeze_lines() -> list[str]:
    try:
        out = subprocess.run(
            [sys.executable, "-m", "pip", "freeze"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if out.returncode != 0:
            return ["torch>=2.0", "pandas>=2.0", "pyyaml>=6.0"]
        keep = []
        for line in out.stdout.splitlines():
            low = line.lower()
            if any(k in low for k in ("torch", "numpy", "pandas", "pyyaml", "sklearn", "xgboost")):
                if "==" not in line and ">=" in line:
                    pkg = line.split(">=")[0].strip()
                    keep.append(f"{pkg}=={line.split('>=')[1].strip()}")
                else:
                    keep.append(line.strip())
        return keep or ["torch>=2.0", "pandas>=2.0"]
    except Exception:
        return ["torch>=2.0", "pandas>=2.0", "pyyaml>=6.0"]


def assemble_model_bundle(
    artifact_dir: Path,
    *,
    experiment_id: str,
    project_id: str,
    runner_type: str,
    metrics: dict[str, Any],
    task_spec_version: int = 1,
    loop_kind: str = "experiment",
    directive_id: int | None = None,
    dsl_hash: str | None = None,
) -> Path:
    bundle = artifact_dir / "model_bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    model_src = None
    for name in ("model.pt", "model.pkl", "model.json"):
        p = artifact_dir / name
        if p.exists():
            model_src = p
            shutil.copy2(p, bundle / name)
            break
    if model_src is None:
        raise BundleIncompleteError("missing model file")
    req_lines = _pip_freeze_lines()
    req_path = bundle / "requirements.txt"
    req_path.write_text("\n".join(req_lines) + "\n", encoding="utf-8")
    if not req_path.read_text(encoding="utf-8").strip():
        raise BundleIncompleteError("empty requirements.txt")
    lock = {
        "xagent_version": (project_root() / "VERSION").read_text(encoding="utf-8").strip()
        if (project_root() / "VERSION").exists()
        else "0.1.0",
        "sandbox_env": "gpt1",
        "python_version": platform.python_version(),
        "runner_type": runner_type,
        "task_spec_version": task_spec_version,
        "experiment_id": experiment_id,
        "project_id": project_id,
        "created_at": _utc_iso(),
        "loop_kind": loop_kind,
    }
    (bundle / "environment.lock.json").write_text(json.dumps(lock, indent=2), encoding="utf-8")
    manifest = {
        "experiment_id": experiment_id,
        "directive_id": directive_id,
        "runner_type": runner_type,
        "dsl_hash": dsl_hash,
        "primary_score": metrics.get("primary_score"),
        "artifact_paths": {"model": model_src.name, "requirements": "requirements.txt"},
    }
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (bundle / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    logs = artifact_dir / "logs.txt"
    if logs.exists():
        shutil.copy2(logs, bundle / "logs.txt")
    return bundle
# AI Generated End
