# AI Generated Start
"""Keep model weight files only for top-N experiments by primary_score."""

from __future__ import annotations

from pathlib import Path

from xagent.shared.config import load_config
from xagent.shared.paths import artifact_dir
from xagent.shared.stores import ExperimentStore

_WEIGHT_NAMES = ("model.pt", "model.pkl", "model.json")


def keep_model_weights_top_n(project_id: str, *, config: dict | None = None) -> int:
    cfg = config or load_config()
    storage = cfg.get("storage") or {}
    return max(1, int(storage.get("keep_model_weights_top_n", 5)))


def top_experiment_ids_by_score(project_id: str, top_n: int) -> set[str]:
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        return set()
    ok = df[df["status"] == "succeeded"].copy()
    if ok.empty:
        return set()
    # AI Generated Start
    def _score(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    ok["primary_score"] = ok["primary_score"].apply(_score)
    # AI Generated End
    ok = ok.dropna(subset=["primary_score"])
    if ok.empty:
        return set()
    # AI Generated Start
    ok = ok.sort_values("primary_score", ascending=False).drop_duplicates("experiment_id", keep="first")
    # AI Generated End
    return set(ok.head(top_n)["experiment_id"].astype(str).tolist())


def _remove_weights_under(path: Path) -> bool:
    removed = False
    for name in _WEIGHT_NAMES:
        p = path / name
        if p.is_file():
            p.unlink()
            removed = True
    return removed


def prune_non_topn_weights(project_id: str, *, top_n: int | None = None) -> list[str]:
    """
    Delete weight checkpoints for experiments outside top-N (by primary_score).
    Code snapshots and logs are never removed.
    Returns list of experiment_ids whose weights were pruned.
    """
    n = top_n if top_n is not None else keep_model_weights_top_n(project_id)
    keep = top_experiment_ids_by_score(project_id, n)
    store = ExperimentStore()
    df = store.get_experiments(project_id)
    if df.empty:
        return []
    pruned: list[str] = []
    for _, row in df.iterrows():
        eid = str(row.get("experiment_id", ""))
        if not eid or eid in keep:
            continue
        if str(row.get("status") or "") != "succeeded":
            continue
        art = artifact_dir(project_id, eid)
        if not art.exists():
            continue
        did = False
        if _remove_weights_under(art):
            did = True
        bundle = art / "model_bundle"
        if bundle.is_dir() and _remove_weights_under(bundle):
            did = True
        if did:
            pruned.append(eid)
    return pruned
# AI Generated End
