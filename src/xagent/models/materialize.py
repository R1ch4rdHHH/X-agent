# AI Generated Start
"""Materialize catalog starter → code_bundle (Model Zoo v2)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import yaml

from xagent.models.catalog.loader import editable_manifest_from_meta, starter_dir, template_dir
from xagent.models.model_config import ModelConfig

_PKG = Path(__file__).resolve().parent


def _train_script_name(template_id: str, task_spec: dict[str, Any] | None) -> str:
    """Pick starter train.py from catalog (always starter/train.py)."""
    return "train.py"


def materialize_bundle(
    model_config: ModelConfig,
    task_spec: dict[str, Any],
    output_dir: str | Path,
    *,
    project_id: str | None = None,
) -> str:
    """
    Copy catalog starter, merge model_config, write editable_manifest + task_spec.
    Returns resolved bundle path.
    """
    tid = model_config.template_id
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    starter = starter_dir(tid)
    if not starter.is_dir():
        raise FileNotFoundError(f"catalog starter missing: {tid}")

    for name in ("model.py", "train.py"):
        src = starter / name
        if src.exists():
            shutil.copy2(src, out / name)
    shutil.copy2(_PKG / "zoo_modules.py", out / "zoo_modules.py")

    cfg_dict = model_config.to_dict()
    (out / "model_config.yaml").write_text(
        yaml.safe_dump(cfg_dict, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    # Legacy snapshot for tooling
    spec_snap = {
        "api_version": "model_spec/v1",
        "name": model_config.name,
        "template_id": tid,
        "input": model_config.input,
        "slots": {},
        "heads": {},
        "training": model_config.training,
        "mutations": [],
    }
    (out / "model_spec.yaml").write_text(
        yaml.safe_dump(spec_snap, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    (out / "task_spec.yaml").write_text(
        yaml.safe_dump(task_spec, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    manifest = editable_manifest_from_meta(tid)
    (out / "editable_manifest.json").write_text(
        json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "requirements.txt").write_text(
        "torch>=2.0\npyyaml>=6.0\npandas>=2.0\nscikit-learn>=1.3\nnumpy>=1.24\n",
        encoding="utf-8",
    )
    in_dim = int((model_config.input or {}).get("dim", 8))
    lineage = {
        "template_id": tid,
        "model_config_snapshot": cfg_dict,
        "channel": model_config.channel,
        "use_starter": model_config.use_starter,
        "deviation": model_config.deviation.model_dump(mode="python"),
    }
    (out / "metadata.json").write_text(
        json.dumps(
            {
                "template_id": tid,
                "name": model_config.name,
                "input_dim": in_dim,
                "lineage": lineage,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    from xagent.models.lineage import write_lineage

    write_lineage(out, lineage)
    return str(out.resolve())


def catalog_template_available(template_id: str) -> bool:
    try:
        template_dir(template_id)
        return starter_dir(template_id).is_dir()
    except FileNotFoundError:
        return False
# AI Generated End
