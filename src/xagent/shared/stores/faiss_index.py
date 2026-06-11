# AI Generated Start
"""FAISS index for insight embeddings (ADR-011)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from xagent.shared.config import load_config


def _import_faiss():
    try:
        import faiss as _f
    except ImportError as e:
        raise ImportError("faiss-cpu required in gpt1") from e
    return _f


def _dim(config: dict[str, Any] | None = None) -> int:
    return int((config or load_config()).get("embedding", {}).get("dimension", 384))


def _normalize(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=1, keepdims=True)
    n = np.where(n == 0, 1.0, n)
    return v / n


class FaissInsightIndex:
    def __init__(self, insights_dir: Path, dimension: int | None = None, config: dict | None = None) -> None:
        self._dir = Path(insights_dir)
        self._dim = dimension or _dim(config)
        self._index = None
        self._ids: list[str] = []

    def rebuild(self, insight_ids: list[str], embeddings: list[list[float]]) -> None:
        if not insight_ids:
            self._index = None
            self._ids = []
            self._rm()
            return
        vecs = np.asarray(embeddings, dtype=np.float32)
        if vecs.shape != (len(insight_ids), self._dim):
            raise ValueError(f"expected ({len(insight_ids)}, {self._dim}), got {vecs.shape}")
        faiss = _import_faiss()
        vecs = _normalize(vecs)
        idx = faiss.IndexFlatIP(self._dim)
        idx.add(vecs)
        self._index = idx
        self._ids = list(insight_ids)
        self.persist()

    def persist(self) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        if self._index is None or not self._ids:
            self._rm()
            return
        _import_faiss().write_index(self._index, str(self._dir / ".faiss"))
        (self._dir / "id_map.json").write_text(json.dumps({"ids": self._ids}), encoding="utf-8")

    def _rm(self) -> None:
        for p in (self._dir / ".faiss", self._dir / "id_map.json"):
            if p.exists():
                p.unlink()

    def load(self) -> bool:
        fp, mp = self._dir / ".faiss", self._dir / "id_map.json"
        if not fp.exists() or not mp.exists():
            return False
        self._index = _import_faiss().read_index(str(fp))
        self._ids = list(json.loads(mp.read_text(encoding="utf-8")).get("ids", []))
        return True

    def search(self, query_embedding: list[float], top_k: int = 3) -> list[tuple[str, float]]:
        if self._index is None and not self.load():
            return []
        if not self._ids:
            return []
        q = _normalize(np.asarray([query_embedding], dtype=np.float32))
        k = min(top_k, len(self._ids))
        scores, indices = self._index.search(q, k)
        out: list[tuple[str, float]] = []
        for i, s in zip(indices[0], scores[0]):
            if i >= 0:
                out.append((self._ids[int(i)], float(s)))
        return out
# AI Generated End
