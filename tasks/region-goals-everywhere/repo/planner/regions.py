"""The region tree."""


class RegionTree:
    """Built from {region: parent}. A top region has None as its parent."""

    def __init__(self, parents: dict):
        self.parents = dict(parents)
        self._children = {region: [] for region in self.parents}
        for region, parent in self.parents.items():
            if parent is not None:
                self._children[parent].append(region)

    def parent(self, region):
        return self.parents[region]

    def children(self, region) -> list:
        return list(self._children[region])

    def tops(self) -> list:
        return [region for region, parent in self.parents.items() if parent is None]

    def level(self, region) -> int:
        level = 1
        while self.parents[region] is not None:
            region = self.parents[region]
            level += 1
        return level

    def top_down(self) -> list:
        """Every region, with each parent before its children."""
        order = self.tops()
        for region in order:
            order.extend(self._children[region])
        return order
