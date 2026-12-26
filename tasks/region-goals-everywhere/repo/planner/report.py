"""A plain-text view of the plan."""


def lines(plan) -> list[str]:
    out = []

    def add(region):
        indent = "  " * (plan.tree.level(region) - 1)
        out.append(f"{indent}{region}: {plan.goal(region):.2f}")
        for child in plan.tree.children(region):
            add(child)

    for top in plan.tree.tops():
        add(top)
    return out
