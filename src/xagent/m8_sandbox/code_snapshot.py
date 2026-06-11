# AI Generated Start
"""Persist per-experiment training code and model structure under artifacts/."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.m4_codegen.model_structure import DSL_FILE, STRUCTURE_FILE, read_model_structure
from xagent.shared.config import load_config, project_root
from xagent.shared.types import Task

CODE_SNAPSHOT_DIR = "code_snapshot"
SNAPSHOT_FILES = (
    "model.py",
    "train.py",
    "requirements.txt",
    "metadata.json",
    "training_hyperparams.json",
    DSL_FILE,
    STRUCTURE_FILE,
)


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def snapshot_dir(artifact_root: Path) -> Path:
    return artifact_root / CODE_SNAPSHOT_DIR


def _copy_file(src: Path, dest: Path) -> None:
    if src.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def _copy_tree_files(src_dir: Path, dest_dir: Path, names: tuple[str, ...]) -> list[str]:
    copied: list[str] = []
    for name in names:
        src = src_dir / name
        if src.is_file():
            _copy_file(src, dest_dir / name)
            copied.append(name)
    return copied


def persist_experiment_code_snapshot(
    artifact_root: Path,
    task: Task,
    *,
    dsl_yaml: str | None = None,
    phase: str = "post_train",
) -> Path:
    """
    Copy training code + structure into artifacts/<eid>/code_snapshot/.
    Also writes artifacts/<eid>/model_structure.txt and dsl.yaml for API/UI.
    """
    artifact_root = Path(artifact_root)
    artifact_root.mkdir(parents=True, exist_ok=True)
    dest = snapshot_dir(artifact_root)
    dest.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    runner_type = str(task.runner_type or "nn")

    if runner_type == "nn" and task.code_bundle_path:
        bundle = Path(task.code_bundle_path)
        if bundle.is_dir():
            copied = _copy_tree_files(bundle, dest, SNAPSHOT_FILES)

    if runner_type == "ml":
        ml_runner = task.ml_runner or "train_xgboost"
        script = project_root() / "src" / "xagent" / "runners" / f"{ml_runner}.py"
        if script.is_file():
            _copy_file(script, dest / "runner.py")
            copied.append("runner.py")
        if task.ml_config_json:
            cfg_path = dest / "ml_config.json"
            cfg_path.write_text(
                json.dumps(task.ml_config_json, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            copied.append("ml_config.json")

    if dsl_yaml and dsl_yaml.strip():
        (artifact_root / "dsl.yaml").write_text(dsl_yaml.strip() + "\n", encoding="utf-8")
        if DSL_FILE not in copied:
            (dest / DSL_FILE).write_text(dsl_yaml.strip() + "\n", encoding="utf-8")

    structure_text = ""
    if dest.is_dir() and any(dest.iterdir()):
        structure_text = read_model_structure(dest)
    elif runner_type == "ml":
        structure_text = (
            "=" * 60 + "\n"
            f"ML 基线 · {task.ml_runner or 'train_xgboost'}\n"
            "=" * 60 + "\n"
        )
    if structure_text:
        (artifact_root / STRUCTURE_FILE).write_text(structure_text, encoding="utf-8")
        if STRUCTURE_FILE not in copied:
            (dest / STRUCTURE_FILE).write_text(structure_text, encoding="utf-8")

    meta = {
        "experiment_id": task.experiment_id,
        "project_id": task.project_id,
        "runner_type": runner_type,
        "code_bundle_path": task.code_bundle_path,
        "ml_runner": task.ml_runner,
        "phase": phase,
        "updated_at": _utc_iso(),
        "files": sorted(set(copied)),
    }
    (artifact_root / "snapshot_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (dest / "snapshot_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return dest


def resolve_code_root(artifact_root: Path) -> Path | None:
    """Prefer frozen per-experiment snapshot over shared code_bundle."""
    artifact_root = Path(artifact_root)
    snap = snapshot_dir(artifact_root)
    if snap.is_dir() and any(snap.iterdir()):
        return snap
    meta_path = artifact_root / "snapshot_meta.json"
    if meta_path.exists():
        try:
            raw = json.loads(meta_path.read_text(encoding="utf-8"))
            p = raw.get("code_bundle_path")
            if p and Path(p).is_dir():
                return Path(p)
        except json.JSONDecodeError:
            pass
    return None


def weights_present(artifact_root: Path) -> bool:
    root = Path(artifact_root)
    for base in (root, root / "model_bundle"):
        for name in ("model.pt", "model.pkl", "model.json"):
            if (base / name).is_file():
                return True
    return False
# AI Generated End
