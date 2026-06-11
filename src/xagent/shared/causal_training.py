# AI Generated Start
"""Causal / DragonNet training loss helpers (shared by catalog starters)."""

from __future__ import annotations

import torch
import torch.nn as nn


def dragonnet_factual_loss(
    out: dict[str, torch.Tensor] | torch.Tensor,
    y: torch.Tensor,
    t: torch.Tensor | None,
) -> torch.Tensor:
    """Factual BCE on mu0/mu1 with treatment mask."""
    if not isinstance(out, dict):
        return nn.functional.binary_cross_entropy_with_logits(out, y)
    if t is None:
        logits = out.get("mu0") or out.get("mu1") or out.get("logits")
        if logits is None:
            raise ValueError("DragonNet loss requires treatment t or logits in output")
        return nn.functional.binary_cross_entropy_with_logits(logits, y)
    mu0, mu1 = out.get("mu0"), out.get("mu1")
    if mu0 is None or mu1 is None:
        logits = out.get("logits") or out.get("mu1")
        return nn.functional.binary_cross_entropy_with_logits(logits, y)
    t = t.view(-1, 1).float()
    pred = t * mu1 + (1.0 - t) * mu0
    return nn.functional.binary_cross_entropy_with_logits(pred, y)


def build_causal_train_loss(loss_ref: str, spec: dict, hp: dict | None = None):
    ref = str(loss_ref or (spec.get("training") or {}).get("loss_ref") or "")
    if ref in ("dragonnet_factual", "dragonnet_loss", "causal_factual"):
        return lambda out, y, t=None: dragonnet_factual_loss(out, y, t)
    return None
# AI Generated End
