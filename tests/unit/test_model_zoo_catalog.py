# AI Generated Start
from xagent.m1_task.task_spec import normalize_task_spec_zoo_fields
from xagent.models.model_zoo_catalog import build_review_model_zoo_context
from xagent.models.registry import list_templates


def test_review_catalog_includes_wide_deep_for_multiclass():
    spec = {"task_type": "multiclass", "modeling_paradigm": "discriminative"}
    ctx = build_review_model_zoo_context(spec)
    ids = {t["template_id"] for t in ctx["templates"]}
    assert "wide_deep_v1" in ids
    assert "mlp_classifier_v1" in ids
    assert "dcn_v1" in ids
    assert "ft_transformer_v1" in ids
    assert "mlp_multilabel_v1" in ids
    assert "mlp_regressor_v1" not in ids
    assert len(ids) == len(list_templates(paradigm="discriminative", task_type="multiclass_classification"))


def test_normalize_syncs_architecture_to_template_id():
    out = normalize_task_spec_zoo_fields(
        {"task_type": "multiclass", "model": {"architecture": "wide_and_deep"}}
    )
    assert out["model"]["template_id"] == "wide_deep_v1"
# AI Generated End
