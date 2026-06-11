# AI Generated Start
"""Default ModelSpec builders per template_id."""

from __future__ import annotations

from typing import Any

from xagent.models.spec import BlockRef, ModelSpec


def _mlp_backbone(hidden: list[int] | None = None) -> BlockRef:
    return BlockRef(block="mlp_stack", params={"hidden_dims": hidden or [128, 64], "dropout": 0.1})


def default_spec(
    template_id: str,
    *,
    input_dim: int,
    out_dim: int = 1,
    name: str | None = None,
) -> ModelSpec:
    builders = {
        "mlp_classifier_v1": _mlp_classifier,
        "mlp_regressor_v1": _mlp_regressor,
        "mlp_multitask_v1": _mlp_multitask,
        "tab_resnet_v1": _tab_resnet,
        "wide_deep_v1": _wide_deep,
        "dcn_v1": _mlp_classifier,
        "dragonnet_v1": _dragonnet,
        "tarnet_v1": _tarnet,
        "cfrnet_v1": _cfrnet,
        "slearner_v1": _slearner,
        "tlearner_v1": _tlearner,
        "vae_tabular_v1": _vae_tabular,
        "cnn_small_v1": _mlp_classifier,
        "resnet18_v1": _mlp_classifier,
        "ft_transformer_v1": _mlp_classifier,
        "mlp_multilabel_v1": _mlp_classifier,
        "mlp_ranking_v1": _mlp_regressor,
    }
    fn = builders.get(template_id, _mlp_classifier)
    spec = fn(input_dim=input_dim, out_dim=out_dim)
    spec.template_id = template_id
    spec.name = name or template_id
    spec.input = {"dim": input_dim, "out_dim": out_dim}
    return spec


def _mlp_classifier(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="mlp_classifier_v1",
        name="mlp_classifier",
        input={"dim": input_dim, "out_dim": out_dim},
        slots={"backbone": _mlp_backbone()},
        heads={"classifier": BlockRef(block="linear_head", params={"out_features": out_dim})},
        training={"loss_ref": "classification_default"},
    )


def _mlp_regressor(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="mlp_regressor_v1",
        name="mlp_regressor",
        input={"dim": input_dim, "out_dim": 1},
        slots={"backbone": _mlp_backbone()},
        heads={"regressor": BlockRef(block="linear_head", params={"out_features": 1})},
        training={"loss_ref": "regression_default"},
    )


def _mlp_multitask(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="mlp_multitask_v1",
        name="mlp_multitask",
        input={"dim": input_dim, "out_dim": out_dim},
        slots={"backbone": _mlp_backbone([256, 128])},
        heads={
            "head_a": BlockRef(block="linear_head", params={"out_features": 1}),
            "head_b": BlockRef(block="linear_head", params={"out_features": 1}),
        },
        training={"loss_ref": "multitask_default"},
    )


def _tab_resnet(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="tab_resnet_v1",
        name="tab_resnet",
        input={"dim": input_dim, "out_dim": out_dim},
        slots={
            "stem": BlockRef(block="mlp_stack", params={"hidden_dims": [128]}),
            "res_stack": BlockRef(block="resblock1d_stack", params={"num_blocks": 3, "width": 128}),
        },
        heads={"head": BlockRef(block="linear_head", params={"out_features": out_dim})},
        training={"loss_ref": "classification_default"},
    )


def _wide_deep(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="wide_deep_v1",
        name="wide_deep",
        input={"dim": input_dim, "out_dim": out_dim},
        slots={
            "wide": BlockRef(block="linear_head", params={"out_features": out_dim}),
            "deep": _mlp_backbone([128, 64]),
        },
        training={"loss_ref": "classification_default"},
    )


def _dragonnet(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="dragonnet_v1",
        name="dragonnet",
        input={"dim": input_dim},
        slots={"representation": _mlp_backbone([200, 200])},
        training={"loss_ref": "dragonnet_factual", "loss_weights": {"factual": 1.0, "propensity": 1.0, "targeted": 1.0}},
    )


def _tarnet(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="tarnet_v1",
        name="tarnet",
        input={"dim": input_dim},
        slots={
            "tower_shared": _mlp_backbone([128]),
            "tower_t": _mlp_backbone([64]),
            "tower_c": _mlp_backbone([64]),
        },
        training={"loss_ref": "tarnet_factual"},
    )


def _cfrnet(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="cfrnet_v1",
        name="cfrnet",
        input={"dim": input_dim},
        slots={"representation": _mlp_backbone([128, 64])},
        training={"loss_ref": "cfrnet_factual", "mmd_weight": 1.0},
    )


def _slearner(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="slearner_v1",
        name="slearner",
        input={"dim": input_dim},
        slots={"backbone": _mlp_backbone([128, 64])},
        training={"loss_ref": "slearner_factual"},
    )


def _tlearner(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="tlearner_v1",
        name="tlearner",
        input={"dim": input_dim},
        slots={
            "model_0": _mlp_backbone([128, 64]),
            "model_1": _mlp_backbone([128, 64]),
        },
        training={"loss_ref": "tlearner_factual"},
    )


def _vae_tabular(*, input_dim: int, out_dim: int) -> ModelSpec:
    return ModelSpec(
        template_id="vae_tabular_v1",
        name="vae_tabular",
        input={"dim": input_dim},
        slots={
            "encoder": BlockRef(
                block="mlp_stack",
                params={"hidden_dims": [128, 64], "latent_dim": 16},
            ),
            "decoder": BlockRef(block="mlp_stack", params={"hidden_dims": [64, 128]}),
        },
        training={"loss_ref": "vae_elbo"},
    )
# AI Generated End
