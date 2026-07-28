# Topic 13 — Hard Questions

### Q1: Implement a running median tracker using `heapq` that returns the median of a stream of numbers in $O(1)$ time and handles insertions in $O(\log N)$.
**Answer**:
```python
import heapq

class MedianFinder:
    def __init__(self):
        # Max-heap for lower half (store negative values)
        self.small = []
        # Min-heap for upper half
        self.large = []

    def add_num(self, num: int) -> None:
        heapq.heappush(self.small, -num)
        # Ensure max of small <= min of large
        if self.small and self.large and (-self.small[0] > self.large[0]):
            val = -heapq.heappop(self.small)
            heapq.heappush(self.large, val)
        
        # Balance sizes (difference at most 1)
        if len(self.small) > len(self.large) + 1:
            val = -heapq.heappop(self.small)
            heapq.heappush(self.large, val)
        elif len(self.large) > len(self.small):
            val = heapq.heappop(self.large)
            heapq.heappush(self.small, -val)

    def find_median(self) -> float:
        if len(self.small) > len(self.large):
            return float(-self.small[0])
        return (-self.small[0] + self.large[0]) / 2.0
```
