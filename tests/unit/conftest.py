# AI Generated Start
"""Shared fixtures for unit tests."""

from __future__ import annotations

import pytest


def complete_business_intent(project_id: str) -> None:
    from xagent.m1_task.intent import confirm_business_intent, save_intent_draft

    save_intent_draft(
        project_id,
        {
            "model_paradigm": "discriminative",
            "task_family": "classification",
            "business_goal_original": "预测二分类目标",
            "business_goal": "预测二分类目标",
            "intent_summary": "测试意图",
            "cost_matrix": {
                "false_positive": {"description": "fp", "cost": 5},
                "false_negative": {"description": "fn", "cost": 2000},
            },
            "deployment": "batch",
            "constraints": [],
        },
    )
    confirm_business_intent(project_id)


@pytest.fixture
def complete_intent():
    return complete_business_intent
# AI Generated End
