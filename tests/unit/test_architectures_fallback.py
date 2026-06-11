# AI Generated Start
from xagent.m3_search.architectures import _fallback_from_directive, _hidden_dims_from_directive
from xagent.shared.llm_yaml_util import strip_markdown_code_fence
from xagent.shared.types import SearchDirective


def test_strip_markdown_fence():
    raw = "```yaml\n- name: mlp\n  nodes: []\n  edges: []\n```"
    assert strip_markdown_code_fence(raw).startswith("- name:")


def test_fallback_uses_hyperparam_hidden_dims():
    d = SearchDirective(
        directive_id=1,
        action="mutate",
        target="nn",
        count=1,
        hyperparams={"hidden_dim_options": [128, 64, 32], "epochs": 50, "pos_weight": 400},
        mutation_focus="128-64-32",
    )
    assert _hidden_dims_from_directive(d) == [128, 64, 32]
    dsl = _fallback_from_directive(d, input_dim=2)
    linear_layers = [n for n in dsl.nodes if n.params.type == "Linear"]
    assert len(linear_layers) == 4
# AI Generated End
