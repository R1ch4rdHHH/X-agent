# AI Generated Start
"""Model Zoo registry tests."""

from __future__ import annotations

from xagent.models.registry import (
    build_default_spec,
    list_templates,
    validate_model_spec,
    zoo_enabled,
)
from xagent.models.template_resolve import resolve_template_id


def test_zoo_enabled_default():
    assert zoo_enabled() is True


def test_resolve_template_auto_discriminative():
    tid = resolve_template_id({"task_type": "binary_classification", "modeling_paradigm": "discriminative"})
    assert tid == "mlp_classifier_v1"


def test_resolve_template_manual():
    tid = resolve_template_id(
        {
            "task_type": "binary_classification",
            "model": {"template_id": "tab_resnet_v1"},
        }
    )
    assert tid == "tab_resnet_v1"


def test_build_default_spec_and_validate():
    task_spec = {
        "task_type": "binary_classification",
        "modeling_paradigm": "discriminative",
    }
    spec = build_default_spec(task_spec, input_dim=12, out_dim=1, name="t0")
    assert spec.template_id == "mlp_classifier_v1"
    assert spec.input["dim"] == 12
    errs = validate_model_spec(spec, task_spec)
    assert errs == []


def test_list_templates_filter():
    items = list_templates(paradigm="causal")
    ids = {t.template_id for t in items}
    assert "dragonnet_v1" in ids
# AI Generated End
