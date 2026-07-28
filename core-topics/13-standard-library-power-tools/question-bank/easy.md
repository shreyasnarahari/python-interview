# Topic 13 — Easy Questions

### Q1: Why should you use `collections.deque` instead of a Python `list` for queue data structures?
**Answer**:
- `list.pop(0)` takes $O(N)$ time because all remaining element pointers in the C array must shift left by 1.
- `deque.popleft()` takes $O(1)$ time because `deque` is implemented as a doubly-linked block ring buffer.

---

### Q2: What does `collections.Counter.most_common(k)` return?
**Answer**:
Returns a list of the `k` most frequent elements and their respective counts, sorted in descending order of frequency.
