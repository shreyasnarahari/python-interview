# Topic 13 — Real Interview Questions & Answers

### Company Tags: Google, Amazon, Databricks

#### Q1 [Amazon]: Write a function `top_k_frequent(words, k)` that returns the `k` most frequent words sorted by frequency descending, breaking ties alphabetically ascending.
```python
from collections import Counter
import heapq

def top_k_frequent(words: list[str], k: int) -> list[str]:
    counts = Counter(words)
    # Heap stores (-freq, word) for min-heap behavior
    heap = [(-freq, word) for word, freq in counts.items()]
    heapq.heapify(heap)
    return [heapq.heappop(heap)[1] for _ in range(k)]

# Verification
words = ["i", "love", "leetcode", "i", "love", "coding"]
assert top_k_frequent(words, 2) == ["i", "love"]
```
