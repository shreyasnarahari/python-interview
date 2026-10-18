# Standard library by problem

**Category: Python standard library.** Choose tools from the operation and memory contract:

- `collections.deque`: bounded or unbounded FIFO work at both ends.
- `collections.Counter`: frequency counting with explicit output ordering.
- `itertools`: lazy iterator composition; `groupby` groups adjacent equal keys.
- `functools`: caching, partial application, and signature-preserving decorators.
- `heapq`: partial ordering when repeatedly extracting extrema.
- `bisect`: insertion and search points in an already sorted sequence.

```python verified
from collections import Counter

counts = Counter(["b", "a", "b", "a", "c"])
ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
assert ordered == [("a", 2), ("b", 2), ("c", 1)]
```

Library calls do not remove the need to define behavior. `Counter.most_common()` does not provide an alphabetical tie-break contract, so add one when deterministic output matters.

Full sorting costs roughly `O(n log n)` in distinct items; a bounded heap can reduce the top-k cost when `k` is small. Measure only after correctness and asymptotics are clear.
