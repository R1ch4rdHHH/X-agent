# AI Generated Start
import numpy as np

from xagent.shared.metrics_eval import _run_definition, _sanitize_cost_definition


def test_sanitize_cost_definition_strips_import():
    raw = "import numpy as np\ndef cost_function(y_true, y_pred):\n    return 1.0\n"
    assert "import" not in _sanitize_cost_definition(raw)
    assert _run_definition(raw, np.array([0, 1]), np.array([0, 1]), None) == 1.0
# AI Generated End
