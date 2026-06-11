# AI Generated Start
from types import SimpleNamespace

from xagent.models.registry import list_discriminative_classification_templates, list_templates
from xagent.models.template_resolve import architecture_to_template_id, resolve_template_id
from xagent.models.zoo_search import _mutations_from_directive


def test_manual_template_override():
    spec = {
        "task_type": "binary_classification",
        "modeling_paradigm": "discriminative",
        "model": {"template_id": "dragonnet_v1"},
    }
    assert resolve_template_id(spec) == "dragonnet_v1"


def test_auto_template_generative():
    spec = {"task_type": "regression", "modeling_paradigm": "generative"}
    assert resolve_template_id(spec) == "vae_tabular_v1"


def test_architecture_alias_wide_and_deep():
    spec = {
        "task_type": "multiclass",
        "modeling_paradigm": "discriminative",
        "model": {"architecture": "wide_and_deep"},
    }
    assert resolve_template_id(spec) == "wide_deep_v1"
    assert architecture_to_template_id("Wide & Deep") == "wide_deep_v1"


def test_wide_deep_focus_does_not_deepen_mlp():
    directive = SimpleNamespace(
        mutation_focus="wide_and_deep_architecture",
        hyperparams={},
    )
    assert _mutations_from_directive(directive) == []


def test_deeper_focus_still_deepens():
    directive = SimpleNamespace(mutation_focus="deeper", hyperparams={})
    muts = _mutations_from_directive(directive)
    assert any(m.get("op") == "deepen" for m in muts)


def test_multiclass_lists_all_discriminative_classifiers():
    ids = {t.template_id for t in list_templates(task_type="multiclass_classification", paradigm="discriminative")}
    expected = {t.template_id for t in list_discriminative_classification_templates()}
    assert ids == expected
    assert "dcn_v1" in ids
    assert "ft_transformer_v1" in ids
    assert "wide_deep_v1" in ids
    assert "mlp_regressor_v1" not in ids
# AI Generated End
