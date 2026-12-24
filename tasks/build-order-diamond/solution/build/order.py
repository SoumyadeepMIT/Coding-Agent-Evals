class CycleError(Exception):
    pass


def build_order(deps, target):
    """List `target` and everything it needs, dependencies first. `deps` maps a name to the names it needs."""
    order, done, in_progress = [], set(), set()

    def visit(name):
        if name in done:
            return
        if name in in_progress:
            raise CycleError(name)
        in_progress.add(name)
        for dep in deps.get(name, []):
            visit(dep)
        in_progress.remove(name)
        done.add(name)
        order.append(name)

    visit(target)
    return order
