# Meta — Python Engineering & Backend Systems Questions

## Company Focus & Interview Philosophy
Meta relies heavily on Python for backend infrastructure, internal developer tooling, and production services (Instagram backend runs on Python/Django). Meta interviewers focus on **CPython memory profiling**, **garbage collection mechanics**, **descriptor protocol/metaprogramming**, and **high-concurrency backend patterns**.

---

## Question 1: Cyclic Reference Garbage Collection Inspection (Memory & GC)
**Difficulty**: Intermediate  
**Round**: Production Debugging & Systems  

### Question
Demonstrate how reference counting fails to deallocate cyclic references in CPython. Write code that uses the `gc` module to programmatically detect and inspect unreachable circular references.

### Detailed Technical Explanation
CPython uses reference counting (`ob_refcnt`) as its primary memory manager. If Object A references Object B and Object B references Object A, deleting the external variables leaves both refcounts at `1`. The **Generational Garbage Collector** periodically sweeps container objects using the Tri-Color Marking algorithm to identify unreachable reference loops where internal `gc_refs` drop to 0.

### Verified Solution
```python
import gc
import sys

class Node:
    def __init__(self, name: str):
        self.name = name
        self.ref = None

def trigger_cyclic_leak():
    n1 = Node("A")
    n2 = Node("B")
    n1.ref = n2
    n2.ref = n1
    # Deleting local variables leaves n1 and n2 referencing each other
    del n1
    del n2

# Verification
gc.disable()  # Pause automatic GC sweeps
trigger_cyclic_leak()
# Force manual collection sweep across Generation 0, 1, 2
collected = gc.collect()
assert collected >= 2  # The 2 cyclic nodes were collected by GC
gc.enable()
```

---

## Question 2: Custom Validation Descriptor (OOP & Metaprogramming)
**Difficulty**: Hard  
**Round**: Framework & API Design  

### Question
Implement a reusable type-checking property descriptor `TypedField(expected_type)` using Python's Descriptor Protocol (`__get__`, `__set__`, `__set_name__`).

### Detailed Technical Explanation
The Descriptor Protocol allows customizing attribute access by implementing `__get__`, `__set__`, or `__delete__`. Python 3.6 introduced `__set_name__(self, owner, name)`, which automatically captures the attribute name assigned in the class body, eliminating manual string arguments.

### Verified Solution
```python
class TypedField:
    def __init__(self, expected_type: type):
        self.expected_type = expected_type
        self.storage_name = ""

    def __set_name__(self, owner, name):
        # Automatically captures attribute name (e.g. 'age')
        self.storage_name = f"_{name}"

    def __get__(self, instance, owner):
        if instance is None:
            return self
        return getattr(instance, self.storage_name, None)

    def __set__(self, instance, value):
        if not isinstance(value, self.expected_type):
            raise TypeError(f"Expected {self.expected_type.__name__}, got {type(value).__name__}")
        setattr(instance, self.storage_name, value)

class UserProfile:
    name = TypedField(str)
    age = TypedField(int)

# Verification Tests
user = UserProfile()
user.name = "Alice"
user.age = 30
assert user.name == "Alice"
assert user.age == 30

try:
    user.age = "thirty"  # Should raise TypeError
    assert False, "Should have raised TypeError"
except TypeError:
    pass
```

---

## Question 3: Group Anagrams in $O(N \cdot K \log K)$ Time (Collections & Standard Library)
**Difficulty**: Intermediate  
**Round**: Backend Coding  

### Question
Given an array of strings `strs`, group the anagrams together using `collections.defaultdict`.

### Detailed Technical Explanation
An anagram has identical character frequencies. Sorting each string of length $K$ yields a canonical key (`"".join(sorted(word))`). Using `collections.defaultdict(list)` eliminates manual `if key not in dict` lookups.

### Verified Solution
```python
from collections import defaultdict

def group_anagrams(strs: list[str]) -> list[list[str]]:
    """
    Group anagrams together using collections.defaultdict.
    Time Complexity: O(N * K log K)
    Space Complexity: O(N * K)
    """
    groups = defaultdict(list)
    for s in strs:
        key = "".join(sorted(s))
        groups[key].append(s)
    return list(groups.values())

# Verification Tests
result = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
assert len(result) == 3
grouped_sets = [set(g) for g in result]
assert {"eat", "tea", "ate"} in grouped_sets
```

---

## Question 4: Memory Profiling via Snapshot Comparisons (`tracemalloc`)
**Difficulty**: Hard  
**Round**: Performance & SRE  

### Question
Write a utility function `detect_memory_growth(func)` that uses `tracemalloc` to take before-and-after snapshots and returns the memory delta in Kilobytes.

### Detailed Technical Explanation
`tracemalloc` traces memory blocks allocated by CPython allocators. Calling `tracemalloc.take_snapshot()` and `snapshot2.compare_to(snapshot1, 'lineno')` pinpoints the exact line numbers allocating uncollected RAM.

### Verified Solution
```python
import tracemalloc

def detect_memory_growth(func, *args, **kwargs) -> float:
    """
    Execute func and return net RAM growth in KB.
    """
    tracemalloc.start()
    snap1 = tracemalloc.take_snapshot()
    
    func(*args, **kwargs)
    
    snap2 = tracemalloc.take_snapshot()
    tracemalloc.stop()
    
    stats = snap2.compare_to(snap1, 'lineno')
    total_bytes = sum(stat.size_diff for stat in stats)
    return total_bytes / 1024.0

# Verification Tests
def allocate_data():
    return [dict(x=i) for i in range(50_000)]

growth_kb = detect_memory_growth(allocate_data)
assert growth_kb > 0
```
