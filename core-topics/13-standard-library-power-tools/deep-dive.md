# Deep-Dive: Standard Library Power Tools

## 1. Executive Summary & Core Philosophy
Python's standard library provides high-performance, C-implemented modules for data structures and algorithms (`collections`, `itertools`, `functools`, `heapq`, `bisect`). Mastering these built-in power tools eliminates reinventing the wheel and achieves optimal time/space complexity.

---

## 2. `collections` Module Internals

### A. `deque` (Double-Ended Queue)
- Implementation: Doubly-linked C block ring buffer (chunks of 62 elements).
- Time Complexity: $O(1)$ appends and pops from **both ends** (`append`, `appendleft`, `pop`, `popleft`).
- Use Case: Queues, BFS graph traversals, sliding windows (`maxlen=K`).

### B. `defaultdict`
- Subclass of `dict` that overrides `__missing__(key)`.
- Invokes a factory function (`int`, `list`, `set`) when a missing key is accessed, avoiding `if key not in d:` checks.

### C. `Counter`
- Subclass of `dict` designed for tallying hashable objects.
- Features: `.most_common(k)` (returns top $k$ items via heap/sort), multiset arithmetic operations (`+`, `-`, `&`, `|`).

### D. `OrderedDict`
- Dict maintaining explicit insertion order operations (e.g., `.move_to_end(key, last=True)`), useful for LRU caches.

---

## 3. `itertools` Module (C-Speed Generators)

Functions in `itertools` produce memory-efficient iterators executing in native C loops:

### A. Infinite Iterators
- `count(start, step)`: $start, start+step, \dots$
- `cycle(iterable)`: Cycles through iterable infinitely.
- `repeat(elem, n)`: Repeats element $n$ times.

### B. Combinatorial Iterators
- `product(*iterables, repeat=1)`: Cartesian product (nested loops equivalent).
- `permutations(iterable, r)`: $P(n, r)$ arrangements where order matters.
- `combinations(iterable, r)`: $C(n, r)$ combinations where order does not matter.

### C. Iterative Filtering & Grouping
- `groupby(iterable, keyfunc)`: Groups consecutive elements matching `keyfunc`.
  - **Crucial Prerequisite**: Input data MUST be sorted by `keyfunc` beforehand!
- `islice(iterable, start, stop, step)`: Slices an iterator without loading the entire collection into memory.

---

## 4. `functools` Module

### A. `@lru_cache(maxsize=128)` / `@cache`
- C-implemented Least Recently Used (LRU) memoization decorator.
- Stores function call results in a hash table linked to a doubly-linked list.
- Features: `.cache_info()`, `.cache_clear()`.

### B. `partial(func, *args, **kwargs)`
- Returns a new partial function application with pre-filled arguments.

### C. `reduce(function, sequence, [initial])`
- Applies a 2-argument function cumulatively to items in sequence, reducing them to a single scalar value.

---

## 5. `heapq` (Min-Heap Algorithm)

`heapq` provides min-heap operations on standard Python `list` structures ($0$-indexed array representation):

- Min-Heap Property: `heap[k] <= heap[2*k + 1]` and `heap[k] <= heap[2*k + 2]`.
- `heappush(heap, item)`: $O(\log N)$
- `heappop(heap)`: $O(\log N)$
- `heapify(lst)`: $O(N)$ in-place heap construction.
- `nlargest(k, lst)` / `nsmallest(k, lst)`: $O(N \log k)$ time, $O(k)$ auxiliary memory.

---

## 6. `bisect` (Binary Search on Sorted Lists)

Provides binary search functions operating on sorted lists in $O(\log N)$ time:

- `bisect_left(a, x)`: Returns index where $x$ should be inserted to maintain sorted order, placing $x$ **before** existing duplicates.
- `bisect_right(a, x)`: Returns index placing $x$ **after** existing duplicates.
- `insort_left(a, x)` / `insort_right(a, x)`: Inserts $x$ into $a$ in sorted order ($O(N)$ due to list pointer shift).

```python
import bisect

sorted_arr = [10, 20, 30, 40, 50]
idx = bisect.bisect_left(sorted_arr, 35)
print(idx)  # Output: 3
```
