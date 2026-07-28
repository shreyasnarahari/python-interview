# Module 13: Standard Library Power Tools

## Overview & Mental Model
Python's standard library provides high-performance C-implemented data structures and algorithmic utilities inside `collections`, `itertools`, `functools`, `heapq`, and `bisect`. Mastering these modules eliminates redundant code and achieves optimal algorithmic complexity.

---

## 1. `collections` Module
- `deque`: Doubly-linked C ring buffer with $O(1)$ appends and pops from both ends (unlike list's $O(N)$ left pops).
- `defaultdict`: Auto-initializes missing keys using a factory function (`int`, `list`, `set`).
- `Counter`: Multi-set hashtable for counting item frequencies ($O(N)$ build, `most_common(k)`).
- `namedtuple` / `@dataclass`: Compact structured tuple/class containers.

---

## 2. `itertools` Module
Fast C-speed iterator generators:
- `chain(*iterables)`: Lazily concatenates multiple iterables.
- `groupby(iterable, keyfunc)`: Groups consecutive matching elements.
- `combinations(iterable, r)` / `permutations(iterable, r)`: Combinatorial generators.
- `islice(iterable, stop)`: Slice an iterator without loading the entire collection into memory.

---

## 3. `functools` Module
- `@lru_cache(maxsize=128)`: Least Recently Used memoization decorator.
- `partial(func, *args, **kwargs)`: Freezes a subset of function arguments.
- `reduce(func, iterable)`: Applies a two-argument rolling function across an array.

---

## 4. `heapq` & `bisect` Modules
- `heapq`: Min-heap algorithm implementation on standard Python lists (`heappush`, `heappop` in $O(\log N)$).
- `bisect`: Binary search on sorted lists (`bisect_left`, `bisect_right` in $O(\log N)$).
