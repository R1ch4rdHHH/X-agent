# AI Generated Start
"""PyTorch building blocks for Model Zoo (copied into code_bundle as zoo_modules.py)."""

from __future__ import annotations

from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class MLPStack(nn.Module):
    def __init__(self, input_dim: int, hidden_dims: list[int], dropout: float = 0.1):
        super().__init__()
        layers: list[nn.Module] = []
        d = input_dim
        for h in hidden_dims:
            layers.extend(
                [
                    nn.Linear(d, h),
                    nn.BatchNorm1d(h),
                    nn.ReLU(),
                    nn.Dropout(dropout),
                ]
            )
            d = h
        self.net = nn.Sequential(*layers)
        self.out_dim = d

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class TabularMoE(nn.Module):
    def __init__(
        self,
        input_dim: int,
        num_experts: int = 4,
        top_k: int = 2,
        expert_hidden: list[int] | None = None,
        gate_hidden: int = 64,
        dropout: float = 0.1,
    ):
        super().__init__()
        expert_hidden = expert_hidden or [128, 64]
        self.num_experts = num_experts
        self.top_k = min(top_k, num_experts)
        self.experts = nn.ModuleList(
            [MLPStack(input_dim, expert_hidden, dropout=dropout) for _ in range(num_experts)]
        )
        self.out_dim = self.experts[0].out_dim
        self.gate = nn.Sequential(
            nn.Linear(input_dim, gate_hidden),
            nn.ReLU(),
            nn.Linear(gate_hidden, num_experts),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        gate_logits = self.gate(x)
        topk = torch.topk(gate_logits, self.top_k, dim=-1)
        weights = F.softmax(topk.values, dim=-1)
        out = torch.zeros(x.size(0), self.out_dim, device=x.device, dtype=x.dtype)
        for i in range(self.top_k):
            idx = topk.indices[:, i]
            w = weights[:, i : i + 1]
            for e in range(self.num_experts):
                mask = idx == e
                if mask.any():
                    out[mask] = out[mask] + w[mask] * self.experts[e](x[mask])
        return out


class ResBlock1d(nn.Module):
    def __init__(self, dim: int, dropout: float = 0.1):
        super().__init__()
        self.fc1 = nn.Linear(dim, dim)
        self.fc2 = nn.Linear(dim, dim)
        self.bn1 = nn.BatchNorm1d(dim)
        self.bn2 = nn.BatchNorm1d(dim)
        self.drop = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = F.relu(self.bn1(self.fc1(x)))
        h = self.drop(self.bn2(self.fc2(h)))
        return F.relu(x + h)


class ResBlock1dStack(nn.Module):
    def __init__(self, dim: int, num_blocks: int = 2, dropout: float = 0.1):
        super().__init__()
        self.blocks = nn.Sequential(*[ResBlock1d(dim, dropout=dropout) for _ in range(num_blocks)])
        self.out_dim = dim

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.blocks(x)


class LinearHead(nn.Module):
    def __init__(self, input_dim: int, out_features: int):
        super().__init__()
        self.fc = nn.Linear(input_dim, out_features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.fc(x)


def _build_block(ref: dict[str, Any], input_dim: int) -> nn.Module:
    bid = str(ref.get("block") or "mlp_stack")
    p = dict(ref.get("params") or {})
    if bid == "mlp_stack":
        return MLPStack(input_dim, list(p.get("hidden_dims") or [128, 64]), float(p.get("dropout", 0.1)))
    if bid == "moe_tabular":
        return TabularMoE(
            input_dim,
            num_experts=int(p.get("num_experts", 4)),
            top_k=int(p.get("top_k", 2)),
            expert_hidden=list(p.get("expert_hidden") or [128, 64]),
            gate_hidden=int(p.get("gate_hidden", 64)),
            dropout=float(p.get("dropout", 0.1)),
        )
    if bid == "resblock1d_stack":
        dim = int(p.get("width") or input_dim)
        return ResBlock1dStack(dim, num_blocks=int(p.get("num_blocks", 2)), dropout=float(p.get("dropout", 0.1)))
    if bid == "linear_head":
        return LinearHead(input_dim, int(p.get("out_features", 1)))
    return MLPStack(input_dim, [64], dropout=0.1)


class MLPClassifier(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int, out_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        backbone_ref = slots.get("backbone") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.backbone = _build_block(backbone_ref, input_dim)
        d = getattr(self.backbone, "out_dim", input_dim)
        heads = spec.get("heads") or {}
        href = heads.get("classifier") or {"block": "linear_head", "params": {"out_features": out_dim}}
        self.head = _build_block(href, d)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        return self.head(self.backbone(x))


class MLPRegressor(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        backbone_ref = slots.get("backbone") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.backbone = _build_block(backbone_ref, input_dim)
        d = getattr(self.backbone, "out_dim", input_dim)
        heads = spec.get("heads") or {}
        href = heads.get("regressor") or {"block": "linear_head", "params": {"out_features": 1}}
        self.head = _build_block(href, d)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        return self.head(self.backbone(x))


class TabResNet(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int, out_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        stem_ref = slots.get("stem") or {"block": "mlp_stack", "params": {"hidden_dims": [128]}}
        self.stem = _build_block(stem_ref, input_dim)
        d = getattr(self.stem, "out_dim", 128)
        res_ref = slots.get("res_stack") or {"block": "resblock1d_stack", "params": {"num_blocks": 2, "width": d}}
        if "width" not in (res_ref.get("params") or {}):
            res_ref.setdefault("params", {})["width"] = d
        self.res = _build_block(res_ref, d)
        d = getattr(self.res, "out_dim", d)
        href = (spec.get("heads") or {}).get("head") or {"block": "linear_head", "params": {"out_features": out_dim}}
        self.head = _build_block(href, d)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        return self.head(self.res(self.stem(x)))


class DragonNet(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        repr_ref = slots.get("representation") or {"block": "mlp_stack", "params": {"hidden_dims": [200, 200]}}
        self.repr = _build_block(repr_ref, input_dim)
        d = getattr(self.repr, "out_dim", 200)
        self.propensity = nn.Sequential(nn.Linear(d, 1))
        self.mu0 = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Linear(64, 1))
        self.mu1 = nn.Sequential(nn.Linear(d, 64), nn.ReLU(), nn.Linear(64, 1))

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        phi = self.repr(x)
        pi = torch.sigmoid(self.propensity(phi))
        mu0 = self.mu0(phi)
        mu1 = self.mu1(phi)
        return {"pi": pi, "mu0": mu0, "mu1": mu1}


class TARNet(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        shared_ref = slots.get("tower_shared") or {"block": "mlp_stack", "params": {"hidden_dims": [128]}}
        self.shared = _build_block(shared_ref, input_dim)
        d = getattr(self.shared, "out_dim", 128)
        t_ref = slots.get("tower_t") or {"block": "mlp_stack", "params": {"hidden_dims": [64]}}
        c_ref = slots.get("tower_c") or {"block": "mlp_stack", "params": {"hidden_dims": [64]}}
        self.tower_t = _build_block(t_ref, d)
        self.tower_c = _build_block(c_ref, d)
        dt = getattr(self.tower_t, "out_dim", 64)
        dc = getattr(self.tower_c, "out_dim", 64)
        self.head_t = nn.Linear(dt, 1)
        self.head_c = nn.Linear(dc, 1)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        h = self.shared(x)
        return {"y1": self.head_t(self.tower_t(h)), "y0": self.head_c(self.tower_c(h))}


class SLearner(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        ref = slots.get("backbone") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.backbone = _build_block(ref, input_dim + 1)
        d = getattr(self.backbone, "out_dim", 64)
        self.head = LinearHead(d, 1)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        if t is None:
            raise ValueError("SLearner requires treatment t")
        xt = torch.cat([x, t.view(-1, 1).float()], dim=1)
        return self.head(self.backbone(xt))


class TLearner(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        ref0 = slots.get("model_0") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        ref1 = slots.get("model_1") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.m0 = _build_block(ref0, input_dim)
        self.m1 = _build_block(ref1, input_dim)
        self.head0 = LinearHead(getattr(self.m0, "out_dim", 64), 1)
        self.head1 = LinearHead(getattr(self.m1, "out_dim", 64), 1)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        return {"y0": self.head0(self.m0(x)), "y1": self.head1(self.m1(x))}


class TabularVAE(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        enc_ref = slots.get("encoder") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        dec_ref = slots.get("decoder") or {"block": "mlp_stack", "params": {"hidden_dims": [64, 128]}}
        latent = int((enc_ref.get("params") or {}).get("latent_dim", 16))
        self.encoder_body = _build_block(enc_ref, input_dim)
        d = getattr(self.encoder_body, "out_dim", 64)
        self.fc_mu = nn.Linear(d, latent)
        self.fc_logvar = nn.Linear(d, latent)
        self.latent_dim = latent
        self.decoder_body = _build_block(dec_ref, latent)
        dd = getattr(self.decoder_body, "out_dim", 128)
        self.out_proj = nn.Linear(dd, input_dim)

    def encode(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.encoder_body(x)
        return self.fc_mu(h), self.fc_logvar(h)

    def reparameterize(self, mu: torch.Tensor, logvar: torch.Tensor) -> torch.Tensor:
        std = torch.exp(0.5 * logvar)
        eps = torch.randn_like(std)
        return mu + eps * std

    def decode(self, z: torch.Tensor) -> torch.Tensor:
        return self.out_proj(self.decoder_body(z))

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        mu, logvar = self.encode(x)
        z = self.reparameterize(mu, logvar)
        recon = self.decode(z)
        return {"recon": recon, "mu": mu, "logvar": logvar}


class SimpleCNN(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int, out_dim: int):
        super().__init__()
        self.net = MLPClassifier(spec, input_dim, out_dim)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        return self.net(x, t)


class WideDeep(nn.Module):
    def __init__(self, spec: dict[str, Any], input_dim: int, out_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        wide_ref = slots.get("wide") or {"block": "linear_head", "params": {"out_features": out_dim}}
        deep_ref = slots.get("deep") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.wide = _build_block(wide_ref, input_dim)
        self.deep = _build_block(deep_ref, input_dim)
        d = getattr(self.deep, "out_dim", 64)
        self.deep_head = LinearHead(d, out_dim)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> torch.Tensor:
        return self.wide(x) + self.deep_head(self.deep(x))


class CFRNet(nn.Module):
    """CFR-Net style: shared repr + two heads (IPM in train loss)."""

    def __init__(self, spec: dict[str, Any], input_dim: int):
        super().__init__()
        slots = spec.get("slots") or {}
        repr_ref = slots.get("representation") or {"block": "mlp_stack", "params": {"hidden_dims": [128, 64]}}
        self.repr = _build_block(repr_ref, input_dim)
        d = getattr(self.repr, "out_dim", 64)
        self.head0 = LinearHead(d, 1)
        self.head1 = LinearHead(d, 1)

    def forward(self, x: torch.Tensor, t: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
        phi = self.repr(x)
        return {"y0": self.head0(phi), "y1": self.head1(phi)}


def build_model(spec: dict[str, Any], input_dim: int, out_dim: int = 1) -> nn.Module:
    tid = str(spec.get("template_id") or "mlp_classifier_v1")
    if tid == "mlp_classifier_v1":
        return MLPClassifier(spec, input_dim, out_dim)
    if tid == "mlp_regressor_v1":
        return MLPRegressor(spec, input_dim)
    if tid == "tab_resnet_v1":
        return TabResNet(spec, input_dim, out_dim)
    if tid == "dragonnet_v1":
        return DragonNet(spec, input_dim)
    if tid == "tarnet_v1":
        return TARNet(spec, input_dim)
    if tid == "slearner_v1":
        return SLearner(spec, input_dim)
    if tid == "tlearner_v1":
        return TLearner(spec, input_dim)
    if tid == "cfrnet_v1":
        return CFRNet(spec, input_dim)
    if tid == "wide_deep_v1":
        return WideDeep(spec, input_dim, out_dim)
    if tid == "vae_tabular_v1":
        return TabularVAE(spec, input_dim)
    if tid in ("cnn_small_v1", "resnet18_v1"):
        return SimpleCNN(spec, input_dim, out_dim)
    return MLPClassifier(spec, input_dim, out_dim)
# AI Generated End
