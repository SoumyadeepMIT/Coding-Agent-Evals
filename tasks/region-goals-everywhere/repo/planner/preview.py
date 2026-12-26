"""Shows what a change would do."""
import copy


def preview(plan, region, goal: float) -> dict:
    """Return the goals that the plan would have after a change."""
    trial = copy.copy(plan)
    trial._goals = dict(plan._goals)
    trial._history = []
    trial.set_goal(region, goal)
    return trial.goals()
