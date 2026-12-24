class Cache:
    """Keeps the `size` most recently used items."""

    def __init__(self, size):
        self.size = size
        self.items = {}

    def get(self, key, default=None):
        if key not in self.items:
            return default
        self.items[key] = self.items.pop(key)
        return self.items[key]

    def put(self, key, value):
        if key in self.items:
            del self.items[key]
        elif len(self.items) >= self.size:
            oldest = next(iter(self.items))
            del self.items[oldest]
        self.items[key] = value
