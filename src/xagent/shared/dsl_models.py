# AI Generated Start
"""Architecture DSL Pydantic models (M3)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class NodeParams(BaseModel):
    type: str
    params: dict[str, Any] = Field(default_factory=dict)


class Node(BaseModel):
    id: str
    params: NodeParams


class ArchitectureDSL(BaseModel):
    name: str
    nodes: list[Node]
    edges: list[tuple[str, str]]
    skip_connections: list[tuple[str, str]] = Field(default_factory=list)
    submodules: dict[str, Any] = Field(default_factory=dict)

    @field_validator("edges", "skip_connections", mode="before")
    @classmethod
    def _coerce_edges(cls, v: Any) -> list[tuple[str, str]]:
        if not v:
            return []
        out: list[tuple[str, str]] = []
        for item in v:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                out.append((str(item[0]), str(item[1])))
        return out

    def node_ids(self) -> set[str]:
        return {n.id for n in self.nodes}

    def validate_dag(self) -> None:
        ids = self.node_ids()
        for a, b in list(self.edges) + list(self.skip_connections):
            if a not in ids or b not in ids:
                raise ValueError(f"edge references unknown node: {a}->{b}")
        indeg = {i: 0 for i in ids}
        adj: dict[str, list[str]] = {i: [] for i in ids}
        for a, b in self.edges:
            adj[a].append(b)
            indeg[b] = indeg.get(b, 0) + 1
        q = [i for i in ids if indeg[i] == 0]
        seen = 0
        while q:
            n = q.pop()
            seen += 1
            for nb in adj[n]:
                indeg[nb] -= 1
                if indeg[nb] == 0:
                    q.append(nb)
        if seen != len(ids):
            raise ValueError("DSL graph contains a cycle")

    def to_yaml_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "nodes": [
                {"id": n.id, "params": {"type": n.params.type, "params": n.params.params}}
                for n in self.nodes
            ],
            "edges": [[a, b] for a, b in self.edges],
            "skip_connections": [[a, b] for a, b in self.skip_connections],
            "submodules": self.submodules,
        }


def parse_dsl_yaml(yaml_text: str) -> ArchitectureDSL:
    import yaml

    data = yaml.safe_load(yaml_text)
    if isinstance(data, list):
        if not data:
            raise ValueError("empty DSL list")
        data = data[0]
    return ArchitectureDSL.model_validate(data)


def parse_dsl_list(yaml_text: str) -> list[ArchitectureDSL]:
    import yaml

    data = yaml.safe_load(yaml_text)
    if isinstance(data, dict):
        return [ArchitectureDSL.model_validate(data)]
    if not isinstance(data, list):
        raise ValueError("expected DSL list or object")
    return [ArchitectureDSL.model_validate(x) for x in data]
# AI Generated End
