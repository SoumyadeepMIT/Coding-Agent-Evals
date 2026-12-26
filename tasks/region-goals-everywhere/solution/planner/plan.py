"""This year's sales goals."""
from planner.regions import RegionTree
from planner.revenue import roll_up, split


class GoalError(ValueError):
    """The goal is not allowed."""


class GoalPlan:
    def __init__(self, tree: RegionTree, leaf_revenue: dict, top_goals: dict):
        self.tree = tree
        self.leaf_revenue = dict(leaf_revenue)
        self.revenue = roll_up(tree, leaf_revenue)
        self._goals = self._starting_goals(top_goals)
        self._set_by_person = frozenset()
        self._history = []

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
        self.set_goals({region: goal})

    def set_goals(self, new_goals: dict) -> None:
        """Set several goals as one change. Either all of them are set or none."""
        if not new_goals:
            return
        for region, goal in new_goals.items():
            if region not in self._goals:
                raise GoalError(f"there is no region called {region}")
            if not goal >= 0:
                raise GoalError(f"{region}: a goal can't be below zero")
        set_by_person = self._set_by_person | set(new_goals)
        goals = self._share_out({**self._goals, **new_goals}, set_by_person)
        self._history.append((self._goals, self._set_by_person))
        self._goals, self._set_by_person = goals, set_by_person

    def _share_out(self, goals: dict, set_by_person: frozenset) -> dict:
        """Return `goals` with every goal that nobody has set worked out again, from the top down."""
        goals = dict(goals)
        for region in self.tree.top_down():
            children = self.tree.children(region)
            if not children:
                continue
            free = [child for child in children if child not in set_by_person]
            left = goals[region] - sum(goals[child] for child in children if child in set_by_person)
            if abs(left) < 1e-9 * max(1, goals[region]):
                left = 0  # only a rounding error is left
            if left < 0 or (left > 0 and not free):
                raise GoalError(f"{region}: the goals set below it can't add up to {goals[region]}")
            if free:
                goals.update(split(left, free, self.revenue))
        return goals

    def set_by_person(self) -> list:
        """The regions whose goals a person has set."""
        return sorted(self._set_by_person)

    def undo(self) -> None:
        """Take back the last change. Does nothing if there is none."""
        if self._history:
            self._goals, self._set_by_person = self._history.pop()

    @classmethod
    def restore(cls, tree: RegionTree, leaf_revenue: dict, goals: dict, set_by_person=()) -> "GoalPlan":
        """Rebuild a plan that was saved."""
        plan = cls(tree, leaf_revenue, {top: goals[top] for top in tree.tops()})
        plan._goals = dict(goals)
        plan._set_by_person = frozenset(set_by_person)
        return plan
