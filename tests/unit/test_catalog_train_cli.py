# AI Generated Start
"""Model Zoo catalog train.py must accept executor CLI args."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "src" / "xagent" / "models" / "catalog"


def test_catalog_starter_train_accepts_executor_args():
    missing: list[str] = []
    for train_py in sorted(CATALOG.glob("*/starter/train.py")):
        text = train_py.read_text(encoding="utf-8")
        if "--experiment_id" not in text or "--data_path" not in text:
            missing.append(str(train_py.relative_to(ROOT)))
    assert not missing, f"missing executor CLI args: {missing}"

# AI Generated End
