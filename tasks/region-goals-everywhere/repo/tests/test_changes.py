import json

import pytest

from planner import GoalError, import_goals, load_plan, preview, save_plan
from tests.test_plan import make_plan


def test_undo_takes_back_a_goal():
    plan = make_plan()
    plan.set_goal("Americas", 60)
    plan.undo()
    assert plan.goal("Americas") == 50
    plan.undo()  # nothing left to undo


def test_import_skips_empty_goals():
    plan = make_plan()
    assert import_goals(plan, "region,goal\nAmericas,60\nNorth,\n") == 1
    assert plan.goal("Americas") == 60


def test_unknown_region_is_refused():
    with pytest.raises(GoalError):
        import_goals(make_plan(), "region,goal\nAtlantis,5\n")


def test_preview_leaves_the_plan_alone():
    plan = make_plan()
    assert preview(plan, "Americas", 60)["Americas"] == 60
    assert plan.goal("Americas") == 50


def test_saved_plan_opens_with_the_same_goals():
    plan = make_plan()
    text = save_plan(plan)
    assert set(json.loads(text)) >= {"parents", "revenue", "goals"}
    assert load_plan(text).goals() == plan.goals()
