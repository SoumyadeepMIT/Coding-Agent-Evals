import pytest

from planner import GoalError, GoalPlan, RegionTree
from planner.report import lines

PARENTS = {"Americas": None, "North": "Americas", "Central": "Americas", "South": "Americas"}


def make_plan():
    return GoalPlan(RegionTree(PARENTS), {"North": 200, "Central": 100, "South": 200}, {"Americas": 50})


def test_starting_goals_follow_last_years_revenue():
    assert make_plan().goals() == {"Americas": 50, "North": 20, "Central": 10, "South": 20}


def test_goal_above_the_parent_is_refused():
    with pytest.raises(GoalError):
        make_plan().set_goal("North", 51)


def test_report():
    assert lines(make_plan()) == ["Americas: 50.00", "  North: 20.00", "  Central: 10.00", "  South: 20.00"]
