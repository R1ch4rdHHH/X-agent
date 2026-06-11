# AI Generated Start
"""Model Zoo mutator tests."""

from __future__ import annotations

from xagent.models.mutators import apply_mutations, widen
from xagent.models.registry import apply_model_mutations, build_default_spec


def test_widen_increases_hidden_dims():
    task_spec = {"task_type": "binary_classification", "modeling_paradigm": "discriminative"}
    spec = build_default_spec(task_spec, input_dim=8, out_dim=1)
    before = list(spec.slots["backbone"].params.get("hidden_dims") or [])
    widened = widen(spec, "backbone", factor=2.0)
    after = list(widened.slots["backbone"].params.get("hidden_dims") or [])
    assert after[0] >= before[0]


def test_apply_mutation_skips_unknown_slot_for_wide_deep():
    from xagent.models.registry import build_default_spec

    task_spec = {
        "task_type": "multiclass",
        "modeling_paradigm": "discriminative",
        "model": {"template_id": "wide_deep_v1"},
    }
    spec = build_default_spec(task_spec, input_dim=4, out_dim=3, template_id="wide_deep_v1")
    out = apply_mutations(spec, [{"op": "widen", "slot": "backbone", "factor": 1.5}])
    assert "backbone" not in out.slots
    assert out.slots["wide"].block == spec.slots["wide"].block


def test_apply_model_mutations_replace_slot():
    task_spec = {"task_type": "binary_classification", "modeling_paradigm": "discriminative"}
    spec = build_default_spec(task_spec, input_dim=8, out_dim=1)
    muts = [
        {
            "op": "replace_slot",
            "slot": "backbone",
            "block": "moe_tabular",
            "params": {"num_experts": 3, "expert_hidden": [32], "top_k": 2},
        }
    ]
    out = apply_model_mutations(spec, muts)
    assert out.slots["backbone"].block == "moe_tabular"
    assert apply_mutations(spec, muts).slots["backbone"].block == "moe_tabular"
# AI Generated End
