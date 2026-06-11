# AI Generated Start
"""L1: register dataset file or directory on a project."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from xagent.dataset.paths import dataset_root, sidecars_dir, source_path
from xagent.dataset.profile.scan import scan_dataset_path
from xagent.shared.paths import ensure_project_dirs, project_dir


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_source(project_id: str, payload: dict[str, Any]) -> None:
    sp = source_path(project_id)
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _link_sidecars(root: Path, project_id: str) -> list[str]:
    linked: list[str] = []
    dest = sidecars_dir(project_id)
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("cat_feat_mappings.json", "state_names.txt", "build_results.json"):
        src = root / name
        if not src.is_file():
            continue
        target = dest / name
        if target.exists() or target.is_symlink():
            target.unlink(missing_ok=True)
        try:
            target.symlink_to(src.resolve())
        except OSError:
            shutil.copy2(src, target)
        linked.append(name)
    return linked


def register_dataset_path(
    project_id: str,
    path: str | Path,
    *,
    display_name: str = "",
    reference_only: bool = True,
) -> dict[str, Any]:
    """Register a file or directory; scan profile into layout.json."""
    ensure_project_dirs(project_id)
    src = Path(path).expanduser().resolve()
    if not src.exists():
        raise FileNotFoundError(path)
    root = project_dir(project_id)
    if src.is_file():
        ext = src.suffix or ".csv"
        uploads = root / "uploads"
        uploads.mkdir(parents=True, exist_ok=True)
        dest = uploads / f"raw{ext}"
        if not dest.exists() or dest.resolve() != src.resolve():
            if reference_only and src.parent == uploads:
                dest = src
            else:
                shutil.copy2(src, dest)
        scan_root = dest
        reg_type = "file"
    else:
        scan_root = src
        reg_type = "dataset_dir"
        _link_sidecars(src, project_id)
    layout = scan_dataset_path(scan_root, project_id=project_id)
    _write_source(
        project_id,
        {
            "registered_at": _utc_iso(),
            "type": reg_type,
            "original_path": str(src),
            "resolved_path": str(scan_root.resolve()),
            "display_name": display_name or src.name,
            "reference_only": reference_only,
            "detected_kind": layout.get("detected_kind"),
        },
    )
    return {"layout": layout, "source": json.loads(source_path(project_id).read_text(encoding="utf-8"))}


def register_tabular_file(project_id: str, dataset_path: str) -> dict[str, Any]:
    """Backward-compatible: copy CSV and register."""
    return register_dataset_path(project_id, dataset_path, reference_only=False)


def load_source(project_id: str) -> dict[str, Any] | None:
    sp = source_path(project_id)
    if not sp.exists():
        return None
    try:
        return json.loads(sp.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

# AI Generated End
