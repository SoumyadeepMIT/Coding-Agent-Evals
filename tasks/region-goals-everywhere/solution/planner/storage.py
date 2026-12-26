"""Saves plans as JSON."""
import json

from planner.plan import GoalPlan
from planner.regions import RegionTree


def save_plan(plan) -> str:
    return json.dumps({
        "parents": plan.tree.parents,
        "revenue": plan.leaf_revenue,
        "goals": plan.goals(),
        "set_by_person": plan.set_by_person(),
    })


def load_plan(text: str) -> GoalPlan:
    data = json.loads(text)
    return GoalPlan.restore(
        RegionTree(data["parents"]), data["revenue"], data["goals"],
        data.get("set_by_person", []),  # files from earlier versions don't have it
    )
