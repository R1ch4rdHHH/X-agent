# AI Generated Start
"""M12: AST security scan for generated code."""

from __future__ import annotations

import ast
from pathlib import Path

_BANNED = frozenset({"eval", "exec", "compile", "__import__", "open", "os", "subprocess", "sys"})


def scan_code(path: str) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    tree = ast.parse(text)
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _BANNED:
                violations.append(f"banned call: {node.func.id}")
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in ("os", "subprocess"):
                    violations.append(f"banned import: {alias.name}")
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in ("os", "subprocess"):
                violations.append(f"banned import from: {node.module}")
    return violations
# AI Generated End
