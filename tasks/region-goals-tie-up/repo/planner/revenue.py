"""Last year's revenue."""
from planner.regions import RegionTree


def roll_up(tree: RegionTree, leaf_revenue: dict) -> dict:
    """Sales are booked in the lowest regions. Return the revenue of every region."""
    revenue = {region: 0 for region in tree.parents}
    for region in reversed(tree.top_down()):
        if not tree.children(region):
            revenue[region] = leaf_revenue.get(region, 0)
        parent = tree.parent(region)
        if parent is not None:
            revenue[parent] += revenue[region]
    return revenue


def split(amount: float, regions: list, revenue: dict) -> dict:
    """Share `amount` among `regions` in proportion to their revenue."""
    total = sum(revenue[region] for region in regions)
    if total == 0:
        return {region: amount / len(regions) for region in regions}
    return {region: amount * revenue[region] / total for region in regions}
