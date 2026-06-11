# AI Generated Start
"""Dataset registry, profile, contract, and runtime loaders."""

from xagent.dataset.contract import (
    contract_path,
    default_contract_from_layout,
    load_contract,
    write_contract,
)
from xagent.dataset.registry import register_dataset_path, register_tabular_file
__all__ = [
    "build_dataloader",
    "contract_path",
    "default_contract_from_layout",
    "load_contract",
    "register_dataset_path",
    "register_tabular_file",
    "uses_dataset_contract",
    "write_contract",
]


def __getattr__(name: str):
    if name == "build_dataloader":
        from xagent.dataset.runtime import build_dataloader

        return build_dataloader
    if name == "uses_dataset_contract":
        from xagent.dataset.runtime import uses_dataset_contract

        return uses_dataset_contract
    raise AttributeError(name)
# AI Generated End
