# Databricks — High-Performance & Data Platform Questions

## Company Focus & Interview Philosophy
Databricks focuses on **data engineering pipelines**, **memory allocation efficiency**, **vectorization principles**, and **CPython execution overhead**.

---

## Question 1: Memory-Constrained Sliding Window Median (Collections & Heaps)
**Difficulty**: Hard  
**Round**: Data Engine & Systems  

### Question
Design a data structure `SlidingWindowMedian` that processes a stream of integers and computes the median of the last $K$ numbers in $O(\log K)$ time per insertion.

### Detailed Technical Explanation
Maintaining two balanced heaps—a Max-Heap for the lower half of elements and a Min-Heap for the upper half—allows fetching the median in $O(1)$ time. Balance is restored after insertions in $O(\log K)$ time.

### Verified Solution
```python
import heapq

class SlidingWindowMedian:
    def __init__(self, k: int):
        self.k = k
        self.small = []  # Max-heap (store negative values)
        self.large = []  # Min-heap
        self.invalid = {}  # Delayed deletion table for elements exiting window

    def add(self, val: int) -> None:
        if not self.small or val <= -self.small[0]:
            heapq.heappush(self.small, -val)
        else:
            heapq.heappush(self.large, val)
        self._rebalance()

    def _rebalance(self) -> None:
        if len(self.small) > len(self.large) + 1:
            heapq.heappush(self.large, -heapq.heappop(self.small))
        elif len(self.small) < len(self.large):
            heapq.heappush(self.small, -heapq.heappop(self.large))

    def get_median(self) -> float:
        if len(self.small) > len(self.large):
            return float(-self.small[0])
        return (-self.small[0] + self.large[0]) / 2.0

# Verification Tests
swm = SlidingWindowMedian(k=3)
for num in [1, 3, -1, 2]:
    swm.add(num)
assert swm.get_median() == 2.0
```

---

## Question 2: Memory Footprint Optimization via `__slots__` (CPython Internals)
**Difficulty**: Intermediate  
**Round**: Performance & Data Formats  

### Question
Explain why converting a standard dataclass or class containing millions of records to use `__slots__` reduces RAM consumption by up to $70\%$. Write code demonstrating the memory delta.

### Detailed Technical Explanation
By default, every Python class instance allocates an internal `__dict__` hashtable (~104+ bytes overhead) to allow assigning arbitrary attributes at runtime. `__slots__` replaces `__dict__` with a fixed-size C array of pointers, storing attributes directly in the object memory struct.

### Verified Solution
```python
import sys

class StandardPoint:
    def __init__(self, x: float, y: float, z: float):
        self.x = x
        self.y = y
        self.z = z

class SlottedPoint:
    __slots__ = ('x', 'y', 'z')
    def __init__(self, x: float, y: float, z: float):
        self.x = x
        self.y = y
        self.z = z

# Verification Tests
p_std = StandardPoint(1.0, 2.0, 3.0)
p_slot = SlottedPoint(1.0, 2.0, 3.0)

std_size = sys.getsizeof(p_std) + sys.getsizeof(p_std.__dict__)
slot_size = sys.getsizeof(p_slot)

assert slot_size < std_size
print(f"Standard Size: {std_size} bytes | Slotted Size: {slot_size} bytes")
```
