# AI Generated Start
import torch
import torch.nn as nn
import yaml
from pathlib import Path
from zoo_modules import build_model


class GeneratedModel(nn.Module):
    def __init__(self):
        super().__init__()
        spec = yaml.safe_load(Path("model_config.yaml").read_text(encoding="utf-8"))
        self._input_dim = int((spec.get("input") or {}).get("dim", 8))
        self._out_dim = int((spec.get("input") or {}).get("out_dim", 1))
        tid = str(spec.get("template_id") or "dragonnet_v1")
        spec_for_build = {
            "template_id": tid,
            "input": spec.get("input") or {},
            "slots": {
                "representation": {
                    "block": "mlp_stack",
                    "params": {"hidden_dims": [200, 200], "dropout": 0.1},
                }
            },
            "training": spec.get("training") or {},
        }
        self._net = build_model(spec_for_build, self._input_dim, self._out_dim)

    def forward(self, x, t=None):
        out = self._net(x, t=t)
        if isinstance(out, dict):
            for key in ("logits", "outcome", "pred", "y", "y_hat", "mu1", "y1", "pi", "mu0"):
                val = out.get(key)
                if isinstance(val, torch.Tensor):
                    return val
            for val in out.values():
                if isinstance(val, torch.Tensor):
                    return val
        return out
# AI Generated End
