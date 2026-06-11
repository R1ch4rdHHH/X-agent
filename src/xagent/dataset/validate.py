# AI Generated Start
"""Validate dataset contract by running one batch."""

from __future__ import annotations

from typing import Any

from xagent.dataset.runtime import build_dataloader


def validate_contract_batch(project_id: str, split: str = "train") -> dict[str, Any]:
    try:
        from xagent.web.sessions import append_session_log

        append_session_log(project_id, f"数据契约验证：读取 {split} 首个 batch…")
    except Exception:
        pass
    loader = build_dataloader(project_id, split)
    batch = next(iter(loader), None)
    if batch is None:
        result = {"ok": False, "error": "empty dataloader"}
        try:
            from xagent.web.sessions import append_session_log

            append_session_log(project_id, "数据契约验证失败：空 batch")
        except Exception:
            pass
        return result
    if isinstance(batch, dict):
        shapes = {k: list(v.shape) if hasattr(v, "shape") else str(type(v)) for k, v in batch.items()}
        result = {"ok": True, "split": split, "batch_shapes": shapes}
    elif isinstance(batch, (list, tuple)) and len(batch) >= 2:
        x, y = batch[0], batch[1]
        result = {
            "ok": True,
            "split": split,
            "batch_shapes": {"x": list(x.shape), "y": list(y.shape)},
        }
    else:
        result = {"ok": True, "split": split, "batch_type": type(batch).__name__}
    try:
        from xagent.web.sessions import append_session_log

        append_session_log(project_id, f"数据契约验证通过: {result.get('batch_shapes') or result.get('batch_type')}")
    except Exception:
        pass
    return result

# AI Generated End
