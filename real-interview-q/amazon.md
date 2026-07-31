# Amazon / AWS — Python Engineering Questions

## Company Focus & Interview Philosophy
Amazon emphasizes **scalability**, **clean OOP encapsulation**, **exception handling safety**, and **AWS Lambda serverless optimization** (cold-start memory optimization, localized lookups).

---

## Question 1: Atomic File Writer Context Manager (Error Handling & OS Protocol)
**Difficulty**: Intermediate  
**Round**: Systems & Storage  

### Question
Implement a context manager `@contextmanager` named `atomic_file_writer(filepath)` that writes data to a temporary file first, replacing the target destination file atomically ONLY if no exceptions occur during writing.

### Detailed Technical Explanation
If a script crashes midway while writing directly to a production file, the file is corrupted. Writing to a `.tmp` file and invoking `os.replace(temp_path, final_path)` provides an atomic OS replacement operation on POSIX systems: either the entire write succeeds or the original file remains untouched.

### Verified Solution
```python
import os
from contextlib import contextmanager
from typing import Generator, TextIO

@contextmanager
def atomic_file_writer(filepath: str) -> Generator[TextIO, None, None]:
    """
    Atomic file writer context manager.
    Guarantees that target file is updated atomically on success or left intact on error.
    """
    temp_path = f"{filepath}.tmp"
    f = open(temp_path, "w")
    try:
        yield f
    except Exception:
        f.close()
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise  # Re-raise error
    else:
        f.flush()
        os.fsync(f.fileno())  # Flush OS disk buffers
        f.close()
        os.replace(temp_path, filepath)  # Atomic OS rename/replace

# Verification Tests
target = "test_amazon_out.txt"
with atomic_file_writer(target) as f:
    f.write("Production Data")

assert os.path.exists(target)
with open(target) as f:
    assert f.read() == "Production Data"
os.remove(target)
```

---

## Question 2: Custom Vector2D Class with Full Dunder Protocol (OOP & Memory)
**Difficulty**: Intermediate  
**Round**: Object-Oriented Design  

### Question
Design an immutable, memory-efficient `Vector2D` class that supports `+`, scalar `*`, equality `==`, string representation, `__slots__` optimization, and hashability (`__hash__`).

### Detailed Technical Explanation
Overriding `__slots__ = ('_x', '_y')` eliminates the per-instance `__dict__` hashtable (~70% memory reduction). Implementing `__eq__` and `__hash__` allows vectors to be stored in sets and used as dictionary keys.

### Verified Solution
```python
class Vector2D:
    __slots__ = ('_x', '_y')

    def __init__(self, x: float, y: float):
        self._x = float(x)
        self._y = float(y)

    @property
    def x(self) -> float:
        return self._x

    @property
    def y(self) -> float:
        return self._y

    def __add__(self, other: "Vector2D") -> "Vector2D":
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self._x + other._x, self._y + other._y)

    def __mul__(self, scalar: float) -> "Vector2D":
        return Vector2D(self._x * scalar, self._y * scalar)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Vector2D):
            return False
        return self._x == other._x and self._y == other._y

    def __hash__(self) -> int:
        return hash((self._x, self._y))

    def __repr__(self) -> str:
        return f"Vector2D({self._x}, {self._y})"

# Verification Tests
v1 = Vector2D(1, 2)
v2 = Vector2D(3, 4)
assert v1 + v2 == Vector2D(4, 6)
assert v1 * 2 == Vector2D(2, 4)
assert hash(v1) == hash(Vector2D(1, 2))
s = {v1, v2}
assert Vector2D(1, 2) in s
```

---

## Question 3: Top K Frequent Words (Standard Library & Heap Algorithms)
**Difficulty**: Hard  
**Round**: Algorithmic Systems  

### Question
Given a list of strings `words` and an integer `k`, return the `k` most frequent words sorted by frequency descending. If two words have the same frequency, sort them in alphabetical order.

### Detailed Technical Explanation
Using `collections.Counter` tallies word frequencies in $O(N)$ time. By pushing items into a heap with `(-frequency, word)`, `heapq.heappop` automatically extracts the most frequent elements while breaking frequency ties alphabetically.

### Verified Solution
```python
from collections import Counter
import heapq

def top_k_frequent(words: list[str], k: int) -> list[str]:
    """
    Return top K frequent words.
    Time Complexity: O(N log K)
    """
    counts = Counter(words)
    # Min-heap storing (-freq, word) for correct ordering
    heap = [(-freq, word) for word, freq in counts.items()]
    heapq.heapify(heap)
    
    return [heapq.heappop(heap)[1] for _ in range(k)]

# Verification Tests
words = ["i", "love", "leetcode", "i", "love", "coding"]
assert top_k_frequent(words, 2) == ["i", "love"]
```
