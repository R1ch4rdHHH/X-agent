# AI Generated Start
"""Reader (P3): load external hints into Proposer/Modifier context."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from xagent.shared.config import load_config, get_data_lake_path
from xagent.shared.paths import project_dir


def load_external_hints(project_id: str | None = None) -> list[dict[str, Any]]:
    cfg = load_config()
    paths: list[Path] = []
    global_path = Path(cfg.get("search", {}).get("external_hints_path", "data_lake/external_hints.json"))
    if not global_path.is_absolute():
        global_path = get_data_lake_path(cfg).parent / "external_hints.json"
    paths.append(global_path)
    if project_id:
        paths.append(project_dir(project_id) / "external_hints.json")
    out: list[dict[str, Any]] = []
    for p in paths:
        if not p.exists():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, list):
                out.extend(data)
            elif isinstance(data, dict) and "hints" in data:
                out.extend(data["hints"])
        except json.JSONDecodeError:
            continue
    return out[:20]
# AI Generated End
