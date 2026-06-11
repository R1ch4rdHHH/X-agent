# AI Generated Start
"""Project paths under data_lake."""

from __future__ import annotations

from pathlib import Path

from xagent.shared.config import get_data_lake_path


def project_dir(project_id: str, base: Path | None = None) -> Path:
    return (base or get_data_lake_path()) / "projects" / project_id


def artifact_dir(project_id: str, experiment_id: str, base: Path | None = None) -> Path:
    return project_dir(project_id, base) / "artifacts" / experiment_id


def ensure_project_dirs(project_id: str, base: Path | None = None) -> Path:
    root = project_dir(project_id, base)
    for name in (
        "uploads",
        "dataset",
        "dataset/sidecars",
        "experiments",
        "insights",
        "artifacts",
        "code_bundle",
        "task_spec_versions",
        "reports",
    ):
        (root / name).mkdir(parents=True, exist_ok=True)
    return root
# AI Generated End
