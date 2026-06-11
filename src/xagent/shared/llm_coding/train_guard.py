# AI Generated Start
"""Guard writes to model.py + whitelisted train.py functions."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from xagent.models.model_config import EditableManifest
from xagent.m12_security.ast_scan import scan_code
from xagent.shared.llm_coding.guard import ArtifactGuard


def _load_manifest(root: Path) -> EditableManifest | None:
    path = root / "editable_manifest.json"
    if not path.exists():
        return None
    import json

    return EditableManifest.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _function_spans(text: str, allowed: set[str]) -> dict[str, tuple[int, int]]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {}
    lines = text.splitlines()
    spans: dict[str, tuple[int, int]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in allowed:
            start = node.lineno - 1
            end = (node.end_lineno or node.lineno) - 1
            spans[node.name] = (start, end)
    return spans


def _line_diff_count(before: str, after: str) -> int:
    import difflib

    return sum(
        1
        for line in difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="")
        if line.startswith("+") or line.startswith("-")
    )


class BundleArtifactGuard(ArtifactGuard):
    """Extends ArtifactGuard with train.py function whitelist."""

    def __init__(self, root: str | Path, manifest: EditableManifest | None = None) -> None:
        self.manifest = manifest or _load_manifest(Path(root).resolve())
        editable = frozenset({"model.py"})
        if self.manifest:
            editable = frozenset({"model.py", "train.py"})
        super().__init__(root, editable)
        self._train_before = ""

    def snapshot(self, rel_paths: frozenset[str]) -> None:
        super().snapshot(rel_paths)
        tp = self._resolve("train.py")
        self._train_before = tp.read_text(encoding="utf-8") if tp.is_file() else ""

    def write_train_function(self, func_name: str, new_body: str) -> list[str]:
        if not self.manifest or func_name not in set(self.manifest.train_py.get("functions") or []):
            raise ValueError(f"train function not editable: {func_name}")
        path = self._resolve("train.py")
        before = path.read_text(encoding="utf-8")
        pattern = rf"(^def {re.escape(func_name)}\([^)]*\):)([\s\S]*?)(?=^def |\Z)"
        m = re.search(pattern, before, flags=re.MULTILINE)
        if not m:
            return [f"train_hook_missing: {func_name}"]
        indent = "    "
        body = new_body.strip("\n")
        if body and not body.startswith(indent):
            body = "\n".join(indent + ln if ln.strip() else ln for ln in body.splitlines()) + "\n"
        after = before[: m.start(2)] + "\n" + body + before[m.end(2) :]
        return self.write("train.py", after)

    def diff_stats(self, after_model: str | None = None, after_train: str | None = None) -> tuple[int, int]:
        model_path = self._resolve("model.py")
        train_path = self._resolve("train.py")
        mb = self._snapshots.get("model.py", model_path.read_text(encoding="utf-8") if model_path.exists() else "")
        ma = after_model if after_model is not None else (model_path.read_text(encoding="utf-8") if model_path.exists() else "")
        tb = self._train_before or (train_path.read_text(encoding="utf-8") if train_path.exists() else "")
        ta = after_train if after_train is not None else (train_path.read_text(encoding="utf-8") if train_path.exists() else "")
        return _line_diff_count(mb, ma), _line_diff_count(tb, ta)
# AI Generated End
