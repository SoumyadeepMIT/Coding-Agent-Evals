"""This year's sales goals. The planning rules are in RULES.md."""
from planner.regions import RegionTree
from planner.revenue import roll_up, split


class GoalError(ValueError):
    """The goal is not allowed."""


class GoalPlan:
    def __init__(self, tree: RegionTree, leaf_revenue: dict, top_goals: dict):
        self.tree = tree
        self.revenue = roll_up(tree, leaf_revenue)
        self._goals = self._starting_goals(top_goals)

    def _starting_goals(self, top_goals: dict) -> dict:
        goals = dict(top_goals)
        for region in self.tree.top_down():
            children = self.tree.children(region)
            if children:
                goals.update(split(goals[region], children, self.revenue))
        return goals

    def goal(self, region) -> float:
        return self._goals[region]

    def goals(self) -> dict:
        return dict(self._goals)

    def set_goal(self, region, goal: float) -> None:
        """Set a region's goal, as asked by a person."""
        if goal < 0:
            raise GoalError(f"{region}: a goal can't be below zero")
        parent = self.tree.parent(region)
        if parent is not None and goal > self._goals[parent]:
            raise GoalError(f"{region}: {goal} is higher than the goal of {parent}")
        self._goals[region] = goal
