import json

import pytest

from planner import GoalError, GoalPlan, RegionTree, import_goals, load_plan, preview, save_plan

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


def csv(**goals):
    return "region,goal\n" + "".join(f"{region},{goal}\n" for region, goal in goals.items())


def test_import_ties_up_and_keeps_its_goals():
    plan = small_plan()
    import_goals(plan, csv(North=35))
    plan.set_goal("Americas", 80)
    assert plan.goals() == pytest.approx({"Americas": 80, "North": 35, "Central": 15, "South": 30})


@pytest.mark.parametrize("rows", [{"North": 60, "Americas": 90}, {"Americas": 90, "North": 60}])
def test_import_row_order_makes_no_difference(rows):
    plan = small_plan()
    import_goals(plan, csv(**rows))
    assert plan.goals() == pytest.approx({"Americas": 90, "North": 60, "Central": 10, "South": 20})


def test_import_can_shift_a_goal_between_regions_that_are_all_set():
    plan = small_plan()
    import_goals(plan, csv(North=20, Central=10, South=20))
    import_goals(plan, csv(North=25, South=15))
    assert plan.goals() == {"Americas": 50, "North": 25, "Central": 10, "South": 15}


def test_a_refused_import_changes_nothing():
    plan = small_plan()
    before = plan.goals()
    for text in (csv(North=30, Central=30), csv(North=30, Atlantis=5), csv(North=30, Central=-1)):
        with pytest.raises(GoalError):
            import_goals(plan, text)
        assert plan.goals() == before
    plan.undo()
    plan.set_goal("Americas", 75)
    assert plan.goal("North") == pytest.approx(30)


def test_undo_takes_back_a_whole_change():
    plan = deep_plan()
    before = plan.goals()
    plan.set_goal("Ta", 3000)
    middle = plan.goals()
    plan.set_goal("Tab", 500)
    plan.undo()
    assert plan.goals() == pytest.approx(middle)
    plan.undo()
    assert plan.goals() == pytest.approx(before)


def test_undo_forgets_that_a_person_set_the_goal():
    plan = small_plan()
    plan.set_goal("North", 35)
    plan.undo()
    plan.set_goal("Americas", 75)
    assert plan.goals() == pytest.approx({"Americas": 75, "North": 30, "Central": 15, "South": 30})


def test_undo_keeps_an_earlier_set_goal():
    plan = small_plan()
    plan.set_goal("North", 35)
    plan.set_goal("North", 25)
    plan.undo()
    plan.set_goal("Americas", 80)
    assert plan.goal("North") == 35


def test_undo_takes_back_an_import_in_one_step():
    plan = small_plan()
    before = plan.goals()
    import_goals(plan, csv(Americas=100, North=50, Central=20))
    plan.undo()
    assert plan.goals() == pytest.approx(before)


def test_preview_ties_up_and_leaves_no_trace():
    plan = small_plan()
    assert preview(plan, "North", 35) == pytest.approx({"Americas": 50, "North": 35, "Central": 5, "South": 10})
    plan.undo()
    plan.set_goal("Americas", 75)
    assert plan.goals() == pytest.approx({"Americas": 75, "North": 30, "Central": 15, "South": 30})


def test_an_opened_plan_remembers_set_goals():
    plan = small_plan()
    plan.set_goal("North", 35)
    opened = load_plan(save_plan(plan))
    assert opened.goals() == pytest.approx(plan.goals())
    opened.undo()
    opened.set_goal("Americas", 80)
    assert opened.goals() == pytest.approx({"Americas": 80, "North": 35, "Central": 15, "South": 30})


def test_the_dashboard_can_still_read_saved_files():
    plan = small_plan()
    plan.set_goal("North", 35)
    data = json.loads(save_plan(plan))
    assert data["parents"] == LEVEL_2
    assert data["revenue"] == {"North": 200, "Central": 100, "South": 200}
    assert data["goals"] == pytest.approx(plan.goals())


def test_files_from_earlier_versions_open_with_nothing_set():
    text = json.dumps({
        "parents": LEVEL_2, "revenue": {"North": 200, "Central": 100, "South": 200},
        "goals": {"Americas": 50, "North": 20, "Central": 10, "South": 20},
    })
    plan = load_plan(text)
    plan.set_goal("Americas", 75)
    assert plan.goals() == pytest.approx({"Americas": 75, "North": 30, "Central": 15, "South": 30})
