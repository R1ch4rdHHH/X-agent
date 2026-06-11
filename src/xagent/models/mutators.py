# AI Generated Start
"""Deterministic ModelSpec mutations."""

from __future__ import annotations

import copy
from typing import Any

from xagent.models.spec import BlockRef, ModelSpec


def _slot_dict(spec: ModelSpec, slot: str) -> dict[str, Any]:
    if slot in spec.slots:
        return spec.slots[slot].model_dump()
    if slot in spec.heads:
        return spec.heads[slot].model_dump()
    raise KeyError(f"unknown slot: {slot}")


def _set_slot(spec: ModelSpec, slot: str, ref: BlockRef) -> None:
    if slot in spec.slots or slot not in spec.heads:
        spec.slots[slot] = ref
    else:
        spec.heads[slot] = ref


def replace_slot(spec: ModelSpec, slot: str, block: str, params: dict[str, Any] | None = None) -> ModelSpec:
    out = spec.model_copy(deep=True)
    _set_slot(out, slot, BlockRef(block=block, params=dict(params or {})))
    out.mutations.append({"op": "replace_slot", "slot": slot, "block": block, "params": params or {}})
    return out


def widen(spec: ModelSpec, slot: str, factor: float = 1.5) -> ModelSpec:
    out = spec.model_copy(deep=True)
    raw = _slot_dict(out, slot)
    p = dict(raw.get("params") or {})
    if "hidden_dims" in p:
        p["hidden_dims"] = [max(8, int(h * factor)) for h in p["hidden_dims"]]
    if "expert_hidden" in p:
        p["expert_hidden"] = [max(8, int(h * factor)) for h in p["expert_hidden"]]
    if "width" in p:
        p["width"] = max(8, int(p["width"] * factor))
    _set_slot(out, slot, BlockRef(block=raw["block"], params=p))
    out.mutations.append({"op": "widen", "slot": slot, "factor": factor})
    return out


def deepen(spec: ModelSpec, slot: str, extra_layers: int = 1) -> ModelSpec:
    out = spec.model_copy(deep=True)
    raw = _slot_dict(out, slot)
    p = dict(raw.get("params") or {})
    if raw.get("block") == "mlp_stack":
        hd = list(p.get("hidden_dims") or [128, 64])
        last = hd[-1] if hd else 64
        for _ in range(extra_layers):
            hd.append(max(32, last // 2))
        p["hidden_dims"] = hd
    _set_slot(out, slot, BlockRef(block=raw["block"], params=p))
    out.mutations.append({"op": "deepen", "slot": slot, "extra_layers": extra_layers})
    return out


def stack_after(spec: ModelSpec, slot: str, block: str = "resblock1d_stack", params: dict[str, Any] | None = None) -> ModelSpec:
    """Append a companion slot `{slot}_stack` used by tab_resnet-style templates."""
    out = spec.model_copy(deep=True)
    p = dict(params or {"num_blocks": 2})
    raw = _slot_dict(out, slot)
    width = int(p.get("width") or (raw.get("params") or {}).get("hidden_dims", [128])[-1])
    p.setdefault("width", width)
    stack_name = f"{slot}_extra"
    _set_slot(out, stack_name, BlockRef(block=block, params=p))
    out.mutations.append({"op": "stack_after", "slot": slot, "block": block, "params": p})
    return out


def add_expert(spec: ModelSpec, slot: str, delta: int = 1) -> ModelSpec:
    out = spec.model_copy(deep=True)
    raw = _slot_dict(out, slot)
    p = dict(raw.get("params") or {})
    p["num_experts"] = int(p.get("num_experts", 4)) + delta
    _set_slot(out, slot, BlockRef(block=raw.get("block", "moe_tabular"), params=p))
    out.mutations.append({"op": "add_expert", "slot": slot, "delta": delta})
    return out


def change_topk(spec: ModelSpec, slot: str, top_k: int) -> ModelSpec:
    out = spec.model_copy(deep=True)
    raw = _slot_dict(out, slot)
    p = dict(raw.get("params") or {})
    p["top_k"] = int(top_k)
    _set_slot(out, slot, BlockRef(block=raw.get("block", "moe_tabular"), params=p))
    out.mutations.append({"op": "change_topk", "slot": slot, "top_k": top_k})
    return out


def set_head(spec: ModelSpec, head: str, out_features: int) -> ModelSpec:
    out = spec.model_copy(deep=True)
    out.heads[head] = BlockRef(block="linear_head", params={"out_features": int(out_features)})
    out.mutations.append({"op": "set_head", "head": head, "out_features": out_features})
    return out


_MUTATORS = {
    "replace_slot": lambda s, m: replace_slot(s, m["slot"], m["block"], m.get("params")),
    "widen": lambda s, m: widen(s, m["slot"], float(m.get("factor", 1.5))),
    "deepen": lambda s, m: deepen(s, m["slot"], int(m.get("extra_layers", 1))),
    "stack_after": lambda s, m: stack_after(s, m["slot"], m.get("block", "resblock1d_stack"), m.get("params")),
    "add_expert": lambda s, m: add_expert(s, m["slot"], int(m.get("delta", 1))),
    "change_topk": lambda s, m: change_topk(s, m["slot"], int(m["top_k"])),
    "set_head": lambda s, m: set_head(s, m["head"], int(m["out_features"])),
}


def _mutation_applicable(spec: ModelSpec, mutation: dict[str, Any]) -> bool:
    op = str(mutation.get("op") or "")
    if op == "set_head":
        head = str(mutation.get("head") or "")
        return bool(head) and head in spec.heads
    slot = mutation.get("slot")
    if not slot:
        return True
    name = str(slot)
    return name in spec.slots or name in spec.heads


def apply_mutation(spec: ModelSpec, mutation: dict[str, Any]) -> ModelSpec:
    if not _mutation_applicable(spec, mutation):
        return spec
    op = str(mutation.get("op") or "")
    fn = _MUTATORS.get(op)
    if not fn:
        raise ValueError(f"unknown mutator: {op}")
    return fn(spec, mutation)


def apply_mutations(spec: ModelSpec, mutations: list[dict[str, Any]]) -> ModelSpec:
    out = spec
    for m in mutations:
        out = apply_mutation(out, m)
    return out
# AI Generated End
