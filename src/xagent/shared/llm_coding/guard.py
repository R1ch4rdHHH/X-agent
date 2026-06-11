# AI Generated Start
"""Safe file writes with ast_scan and rollback."""

from __future__ import annotations

import ast
from pathlib import Path

from xagent.m12_security.ast_scan import scan_code


class ArtifactGuard:
    def __init__(self, root: str | Path, editable_paths: frozenset[str]) -> None:
        self.root = Path(root).resolve()
        self.editable_paths = editable_paths
        self._snapshots: dict[str, str] = {}

    def snapshot(self, rel_paths: frozenset[str]) -> None:
        self._snapshots.clear()
        for rel in rel_paths:
            path = self._resolve(rel)
            if path.is_file():
                self._snapshots[rel] = path.read_text(encoding="utf-8")

    def write(self, rel_path: str, content: str) -> list[str]:
        if rel_path not in self.editable_paths:
            raise ValueError(f"path not editable: {rel_path}")
        try:
            ast.parse(content)
        except SyntaxError as exc:
            return [f"syntax_error: {exc}"]
        path = self._resolve(rel_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return scan_code(str(path))

    def rollback(self) -> None:
        for rel, text in self._snapshots.items():
            self._resolve(rel).write_text(text, encoding="utf-8")

    def _resolve(self, rel_path: str) -> Path:
        path = Path(rel_path)
        resolved = (path if path.is_absolute() else self.root / path).resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise ValueError(f"path escapes bundle: {rel_path}") from exc
        return resolved
# AI Generated End
