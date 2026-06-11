# AI Generated Start
"""CI: all catalog templates must materialize."""

from __future__ import annotations

from pathlib import Path

import pytest

from xagent.models.catalog.bootstrap import bootstrap_all
from xagent.models.catalog.loader import build_model_config_for_template, list_catalog_templates
from xagent.models.materialize import materialize_bundle


@pytest.fixture(scope="module", autouse=True)
def _bootstrap():
    bootstrap_all()


@pytest.mark.parametrize("template_id", list_catalog_templates())
def test_catalog_template_materializes(tmp_path: Path, template_id: str):
    mc = build_model_config_for_template(template_id, name="ci", input_dim=4, out_dim=1)
    out = materialize_bundle(mc, {"task_type": "binary_classification"}, tmp_path / template_id)
    assert (Path(out) / "model.py").is_file()
    assert (Path(out) / "model_config.yaml").is_file()
# AI Generated End
