# AI Generated Start
"""Wide & Deep search mutation tests."""

from __future__ import annotations

from types import SimpleNamespace

from xagent.models.zoo_search import generate_model_specs


def test_wide_deep_multi_candidate_avoids_backbone_slot(monkeypatch):
    monkeypatch.setattr(
        "xagent.models.zoo_search._mutations_from_review",
        lambda _pid: [],
    )
    task_spec = {
        "task_type": "multiclass",
        "modeling_paradigm": "discriminative",
        "model": {"template_id": "wide_deep_v1"},
    }
    directive = SimpleNamespace(
        directive_id="d1",
        count=3,
        mutation_focus="wide_deep_hyperparams",
        hyperparams={},
    )
    specs = generate_model_specs("proj_wide_deep", directive, task_spec, input_dim=4, out_dim=3)
    assert len(specs) == 3
    for spec in specs:
        assert "backbone" not in spec.slots
        assert "wide" in spec.slots
        assert "deep" in spec.slots

# AI Generated End
