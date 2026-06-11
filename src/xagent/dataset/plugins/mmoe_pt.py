# AI Generated Start
"""Built-in IterableDataset for causal-mmoe-style .pt shards."""

from __future__ import annotations

import os
import random
from pathlib import Path
from typing import Any, Iterator

import torch
from torch.utils.data import DataLoader, IterableDataset


def _collect_shards(root: Path, split: str) -> list[str]:
    sp = root / split
    if not sp.is_dir():
        return []
    out: list[str] = []
    for dirpath, _, filenames in os.walk(sp):
        for name in filenames:
            if name.endswith(".pt"):
                out.append(os.path.join(dirpath, name))
    return sorted(out)


class MmoePtIterableDataset(IterableDataset):
    def __init__(
        self,
        root_path: str | Path,
        split: str = "train",
        batch_size: int = 256,
        seed: int = 42,
        max_batches_per_epoch: int | None = None,
    ):
        super().__init__()
        self.root = Path(root_path)
        self.split = split
        self.batch_size = max(1, int(batch_size))
        self.rng = random.Random(seed)
        self.max_batches = max_batches_per_epoch
        self.pt_files = _collect_shards(self.root, split)

    def __iter__(self) -> Iterator[dict[str, torch.Tensor]]:
        if not self.pt_files:
            return
        files = list(self.pt_files)
        self.rng.shuffle(files)
        batches = 0
        for filepath in files:
            data = torch.load(filepath, weights_only=True, map_location="cpu")
            states = data["states"].float()
            label_key = "outcome" if "outcome" in data else "y_pk"
            labels = data[label_key].float()
            treatment = None
            for tkey in ("treatment", "t", "arm", "action"):
                if tkey in data:
                    treatment = data[tkey].float()
                    break
            n = states.shape[0]
            for i in range(0, n, self.batch_size):
                end = min(i + self.batch_size, n)
                row: dict[str, torch.Tensor] = {
                    "states": states[i:end],
                    "labels": labels[i:end].reshape(-1, 1),
                }
                if treatment is not None:
                    row["treatment"] = treatment[i:end].reshape(-1, 1)
                yield row
                batches += 1
                if self.max_batches is not None and batches >= self.max_batches:
                    return


def build_mmoe_dataloader(contract: dict[str, Any], split: str) -> DataLoader:
    args = (contract.get("loader") or {}).get("args") or {}
    ds = MmoePtIterableDataset(
        contract.get("root_path") or "",
        split=split,
        batch_size=int(args.get("batch_size", 256)),
        seed=int(args.get("seed", 42)),
        max_batches_per_epoch=args.get("max_batches_per_epoch"),
    )
    return DataLoader(
        ds,
        batch_size=None,
        num_workers=int(args.get("num_workers", 0)),
    )

# AI Generated End
