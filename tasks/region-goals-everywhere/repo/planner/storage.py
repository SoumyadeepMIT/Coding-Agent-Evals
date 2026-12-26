"""Saves plans as JSON."""
import json

from planner.plan import GoalPlan
from planner.regions import RegionTree


def save_plan(plan) -> str:
    return json.dumps({
        "parents": plan.tree.parents,
        "revenue": plan.leaf_revenue,
        "goals": plan.goals(),
    })


def load_plan(text: str) -> GoalPlan:
    data = json.loads(text)
    tree = RegionTree(data["parents"])
    plan = GoalPlan(tree, data["revenue"], {top: data["goals"][top] for top in tree.tops()})
    for region, goal in data["goals"].items():
        plan._goals[region] = goal
    return plan
