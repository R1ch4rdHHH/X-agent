# AI Generated Start
"""M6b: Optuna-backed hyperparameter suggestions for Proposer."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

from xagent.m2_meta.manifest import load_manifest
from xagent.shared.config import load_config, get_data_lake_path


def _study_path(project_id: str) -> Path:
    cfg = load_config()
    base = Path(cfg.get("storage", {}).get("optuna_study_dir", "./data_lake/optuna_studies"))
    if not base.is_absolute():
        base = get_data_lake_path(cfg) / "optuna_studies"
    return Path(base) / project_id


def suggest_bo_params(project_id: str) -> dict[str, Any]:
    """Return hyperparams dict + bo_rationale; empty if Optuna unavailable."""
    manifest = load_manifest(project_id) or {}
    space = manifest.get("search_space_suggestions") or {}
    lr_range = space.get("learning_rate_range") or [1e-4, 1e-2]
    bs_choices = space.get("batch_size_choices") or [128, 256, 512]
    try:
        import optuna

        study_path = _study_path(project_id)
        study_path.parent.mkdir(parents=True, exist_ok=True)
        storage = f"sqlite:///{study_path / 'study.db'}"
        study = optuna.create_study(
            study_name=project_id,
            storage=storage,
            load_if_exists=True,
            direction="maximize",
        )

        def objective(trial: optuna.Trial) -> float:
            trial.suggest_float("learning_rate", float(lr_range[0]), float(lr_range[-1]), log=True)
            trial.suggest_categorical("batch_size", list(bs_choices))
            return 0.0

        study.optimize(objective, n_trials=1, show_progress_bar=False)
        t = study.trials[-1]
        params = dict(t.params)
        params["bo_rationale"] = f"Optuna trial #{t.number}"
        return params
    except Exception:
        lr0, lr1 = float(lr_range[0]), float(lr_range[-1])
        return {
            "learning_rate": 10 ** (random.uniform(math.log10(lr0), math.log10(lr1))),
            "batch_size": random.choice(list(bs_choices)),
            "bo_rationale": "random sample from manifest search_space (Optuna fallback)",
        }
# AI Generated End
