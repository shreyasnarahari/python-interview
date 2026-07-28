# Topic 13 — Medium Questions

### Q1: What pre-requisite is required before calling `itertools.groupby(data, key)`?
**Answer**:
The input `data` **must be sorted by the key function** beforehand! `itertools.groupby` only groups *consecutive* matching elements; non-consecutive duplicates will generate separate groups.

---

### Q2: How does `heapq.nlargest(k, iterable)` differ from `sorted(iterable)[-k:]`?
**Answer**:
- `sorted()` sorts the entire dataset in $O(N \log N)$ time and $O(N)$ space.
- `heapq.nlargest()` uses a min-heap size $k$ to find the top $k$ elements in $O(N \log k)$ time and $O(k)$ auxiliary space—much faster for large datasets where $k \ll N$.
