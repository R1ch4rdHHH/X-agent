# AI Generated Start
"""NODE_MAP MVP — tabular MLP + simple CNN."""

NODE_MAP: dict[str, str] = {
    "Linear": "nn.Linear",
    "BatchNorm1d": "nn.BatchNorm1d",
    "ReLU": "nn.ReLU",
    "LeakyReLU": "nn.LeakyReLU",
    "Dropout": "nn.Dropout",
    "Flatten": "nn.Flatten",
    "Conv2d": "nn.Conv2d",
    "BatchNorm2d": "nn.BatchNorm2d",
    "MaxPool2d": "nn.MaxPool2d",
    "AdaptiveAvgPool2d": "nn.AdaptiveAvgPool2d",
}


def torch_ctor(node_type: str) -> str:
    if node_type not in NODE_MAP:
        raise KeyError(node_type)
    return NODE_MAP[node_type]
# AI Generated End
