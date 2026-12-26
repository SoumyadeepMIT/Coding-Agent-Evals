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
        self._set_by_person = set()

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

        # Work on copies, so that a refused change leaves the plan as it was.
        goals = {**self._goals, region: goal}
        fixed = self._set_by_person | {region}
        self._share_out(region, goals, fixed)
        if parent is not None:
            self._share_out(parent, goals, fixed)
        self._goals, self._set_by_person = goals, fixed

    def _share_out(self, region, goals: dict, fixed: set) -> None:
        """Make everything below `region` tie up with its goal, without touching goals in `fixed`."""
        children = self.tree.children(region)
        if not children:
            return
        free = [child for child in children if child not in fixed]
        left = goals[region] - sum(goals[child] for child in children if child in fixed)
        if abs(left) < 1e-9 * max(1, goals[region]):
            left = 0  # only a rounding error is left
        if left < 0 or (left > 0 and not free):
            raise GoalError(f"{region}: the goals set below it can't add up to {goals[region]}")
        if free:
            goals.update(split(left, free, self.revenue))
        for child in free:
            self._share_out(child, goals, fixed)
