# AI Generated Start
from xagent.m1_task.task_spec import normalize_cost_function_definition
from xagent.shared.metrics_eval import is_executable_cost_definition


def test_prose_replaced_with_executable():
    prose = "基于均等代价矩阵（误判代价均为1）在留出集上计算的误分类率"
    code, note = normalize_cost_function_definition("multiclass", prose)
    assert note == prose
    assert is_executable_cost_definition(code)
    assert "cost_function" in code


def test_valid_python_kept():
    code_in = "fp * 5 + fn * 2000"
    code, note = normalize_cost_function_definition("binary_classification", code_in)
    assert note is None
    assert "fp" in code
# AI Generated End
