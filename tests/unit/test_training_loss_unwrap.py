# AI Generated Start
"""dry_run_fit_check handles dict forward outputs (causal zoo)."""

from __future__ import annotations

import torch
import torch.nn as nn

from xagent.shared.training_loss import dry_run_fit_check


class _DictModel(nn.Module):
    def forward(self, x):
        return {"mu1": torch.zeros(x.shape[0], 1)}


def test_dry_run_fit_check_unwraps_dict_output():
    model = _DictModel()
    x = torch.randn(4, 3)
    dry_run_fit_check(model, x, {"task_type": "binary_classification"}, hp={})
# AI Generated End
