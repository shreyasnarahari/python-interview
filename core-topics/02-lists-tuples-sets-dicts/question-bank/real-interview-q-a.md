# Topic 02 — Real Interview Questions & Answers

### Company Tags: Meta, Netflix, Uber

#### Q1 [Meta]: Implement an In-Memory LRU Cache using Python built-in collections in $O(1)$ time complexity.
```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self.cache:
            return -1
        # Move key to end to mark as recently used
        self.cache.move_to_end(key)
        return self.cache[key]

    def put(self, key: int, value: int) -> None:
        if key in self.cache:
            self.cache.move_to_end(key)
        self.cache[key] = value
        if len(self.cache) > self.capacity:
            # Pop least recently used item (first item)
            self.cache.popitem(last=False)

# Verification
lru = LRUCache(2)
lru.put(1, 1)
lru.put(2, 2)
assert lru.get(1) == 1
lru.put(3, 3)  # evicts key 2
assert lru.get(2) == -1
```
