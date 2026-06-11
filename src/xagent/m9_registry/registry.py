# AI Generated Start
"""M9: model registry — register + promote (ADR-012)."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.m8_sandbox.bundle import BundleIncompleteError
from xagent.m1_task.task_spec import load_task_spec
from xagent.shared.config import load_config
from xagent.shared.paths import artifact_dir, project_dir
from xagent.shared.stores import ExperimentStore


def _registry_root() -> Path:
    cfg = load_config()
    return Path(cfg["storage"]["model_registry_path"])


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _validate_bundle(bundle: Path, runner_type: str) -> None:
    req = bundle / "requirements.txt"
    if not req.exists() or not req.read_text(encoding="utf-8").strip():
        raise BundleIncompleteError("requirements.txt missing")
    model_ok = any((bundle / n).exists() for n in ("model.pt", "model.pkl", "model.json"))
    if not model_ok:
        raise BundleIncompleteError("model file missing")


def register_model(
    experiment_id: str,
    *,
    project_id: str,
    loop_kind: str = "experiment",
) -> Path:
    art = artifact_dir(project_id, experiment_id)
    src_bundle = art / "model_bundle"
    if not src_bundle.is_dir():
        raise BundleIncompleteError(f"no model_bundle at {src_bundle}")
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    row = df[df["experiment_id"] == experiment_id]
    runner_type = str(row.iloc[0]["runner_type"]) if not row.empty else "nn"
    _validate_bundle(src_bundle, runner_type)
    lock_path = src_bundle / "environment.lock.json"
    if lock_path.exists():
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["loop_kind"] = loop_kind
        lock_path.write_text(json.dumps(lock, indent=2), encoding="utf-8")
    dest = _registry_root() / "candidates" / project_id / experiment_id / "model_bundle"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src_bundle, dest)
    spec = load_task_spec(project_id) or {}
    card = [
        f"# Model Card — {experiment_id}",
        f"- Project: {project_id}",
        f"- Loop: {loop_kind}",
        f"- Registered: {_utc_iso()}",
        f"- Goal: {spec.get('business_ref', {}).get('business_goal', '')}",
    ]
    (dest.parent / "model_card.md").write_text("\n".join(card) + "\n", encoding="utf-8")
    return dest


def promote_to_production(experiment_id: str, *, project_id: str) -> str:
    register_model(experiment_id, project_id=project_id, loop_kind="task_final")
    prod = _registry_root() / "production" / project_id
    prod.mkdir(parents=True, exist_ok=True)
    src = _registry_root() / "candidates" / project_id / experiment_id / "model_bundle"
    dst = prod / "model_bundle"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    current = prod / "current"
    if current.exists() or current.is_symlink():
        current.unlink()
    current.symlink_to(f"../candidates/{project_id}/{experiment_id}")
    serve = prod / "serve"
    serve.mkdir(exist_ok=True)
    (serve / "predict.py").write_text(
        '# AI Generated Start\nfrom fastapi import FastAPI\napp = FastAPI()\n@app.get("/health")\ndef health():\n    return {"ok": True}\n# AI Generated End\n',
        encoding="utf-8",
    )
    port = 9000 + (hash(project_id) % 500)
    return f"http://127.0.0.1:{port}"
# AI Generated End
