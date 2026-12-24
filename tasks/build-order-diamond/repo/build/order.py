class CycleError(Exception):
    pass


def build_order(deps, target):
    """List `target` and everything it needs, dependencies first. `deps` maps a name to the names it needs."""
    order, seen = [], set()

    def visit(name):
        if name in seen:
            raise CycleError(name)
        seen.add(name)
        for dep in deps.get(name, []):
            visit(dep)
        order.append(name)

    visit(target)
    return order
