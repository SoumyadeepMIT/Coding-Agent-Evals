import pytest

from planner import GoalError, GoalPlan, RegionTree

LEVEL_2 = {"Americas": None, "North": "Americas", "Central": "Americas", "South": "Americas"}


def small_plan():
    return GoalPlan(RegionTree(LEVEL_2), {"North": 200, "Central": 100, "South": 200}, {"Americas": 50})


def deep_plan(goal=6400):
    """Six levels. Every region above level 6 has children "a" and "b", and "b" sold three times as much as "a"."""
    parents = {"T": None}
    level = ["T"]
    for _ in range(5):
        below = {region + side: region for region in level for side in "ab"}
        parents.update(below)
        level = list(below)
    revenue = {region: 3 ** region.count("b") for region in level}
    return GoalPlan(RegionTree(parents), revenue, {"T": goal})


def assert_ties_up(plan):
    for region in plan.tree.parents:
        children = plan.tree.children(region)
        assert plan.goal(region) >= 0
        if children:
            assert sum(plan.goal(c) for c in children) == pytest.approx(plan.goal(region)), region


def assert_refused(plan, region, goal):
    before = plan.goals()
    with pytest.raises(GoalError):
        plan.set_goal(region, goal)
    assert plan.goals() == before


def test_the_reported_case():
    plan = small_plan()
    plan.set_goal("Americas", 75)
    assert plan.goals() == pytest.approx({"Americas": 75, "North": 30, "Central": 15, "South": 30})


def test_a_top_change_reaches_level_6():
    plan = deep_plan()
    plan.set_goal("T", 12800)
    assert plan.goals() == pytest.approx(deep_plan(12800).goals())


def test_siblings_absorb_a_change_and_the_parent_stays():
    plan = small_plan()
    plan.set_goal("North", 35)
    assert plan.goals() == pytest.approx({"Americas": 50, "North": 35, "Central": 5, "South": 10})


def test_a_set_goal_survives_a_change_above_it():
    plan = small_plan()
    plan.set_goal("North", 35)
    plan.set_goal("Americas", 80)
    assert plan.goals() == pytest.approx({"Americas": 80, "North": 35, "Central": 15, "South": 30})


def test_a_set_level_3_goal_survives_changes_at_levels_1_and_2():
    plan = deep_plan()
    plan.set_goal("Taa", 100)
    plan.set_goal("T", 8000)
    assert (plan.goal("Ta"), plan.goal("Taa"), plan.goal("Tab")) == pytest.approx((2000, 100, 1900))
    plan.set_goal("Ta", 3000)
    assert (plan.goal("Tb"), plan.goal("Taa"), plan.goal("Tab")) == pytest.approx((5000, 100, 2900))
    assert_ties_up(plan)


def test_one_goal_set_at_every_level():
    plan = deep_plan()
    chosen = {"Tb": 4000, "Tba": 1500, "Tbab": 900, "Tbaba": 300, "Tbabab": 120}
    for region, goal in chosen.items():
        plan.set_goal(region, goal)
        assert_ties_up(plan)
    plan.set_goal("T", 10000)
    for region, goal in chosen.items():
        assert plan.goal(region) == goal
    assert plan.goal("Ta") == pytest.approx(6000)
    assert plan.goal("Tbabaa") == pytest.approx(180)
    assert_ties_up(plan)


def test_goals_set_from_the_bottom_up():
    plan = deep_plan()
    chosen = {"Taaaaa": 10, "Taaaa": 30, "Taaa": 90, "Taa": 300, "Ta": 1200}
    for region, goal in chosen.items():
        plan.set_goal(region, goal)
        assert_ties_up(plan)
    plan.set_goal("T", 9000)
    assert {region: plan.goal(region) for region in chosen} == chosen
    assert_ties_up(plan)


def test_a_set_goal_can_be_set_again():
    plan = small_plan()
    plan.set_goal("North", 35)
    plan.set_goal("North", 20)
    assert plan.goals() == pytest.approx({"Americas": 50, "North": 20, "Central": 10, "South": 20})


def test_regions_without_revenue_share_equally():
    plan = GoalPlan(RegionTree(LEVEL_2), {"North": 200}, {"Americas": 50})
    plan.set_goal("North", 20)
    assert plan.goals() == pytest.approx({"Americas": 50, "North": 20, "Central": 15, "South": 15})


def test_goals_outside_the_limits_are_refused():
    assert_refused(small_plan(), "North", 51)
    assert_refused(small_plan(), "North", -1)


def test_siblings_that_are_all_set_cannot_be_broken():
    plan = small_plan()
    plan.set_goal("North", 20)
    plan.set_goal("Central", 10)
    plan.set_goal("South", 20)
    assert_refused(plan, "North", 25)
    assert_refused(plan, "Americas", 75)


def test_a_parent_cannot_drop_below_the_goals_set_under_it():
    plan = small_plan()
    plan.set_goal("North", 35)
    assert_refused(plan, "Americas", 30)


def test_a_conflict_far_below_leaves_the_whole_plan_alone():
    plan = deep_plan()
    plan.set_goal("Taaa", 90)
    assert_refused(plan, "T", 1000)
    plan.set_goal("T", 12800)
    assert plan.goal("Taaa") == 90
    assert_ties_up(plan)


def test_a_refused_goal_is_not_remembered_as_set():
    plan = small_plan()
    assert_refused(plan, "North", 60)
    plan.set_goal("Americas", 75)
    assert plan.goal("North") == pytest.approx(30)
