# Reference counting and cyclic GC

**Category: versioned CPython implementation.** CPython uses reference counting for ordinary object lifetime and a cyclic collector for unreachable reference cycles. Reaching refcount zero invokes deallocation; it does not promise an immediate return of all memory to the operating system.

The traditional CPython cyclic-GC mechanism computes trial reference counts and subtracts references internal to a candidate set, then uses reachability to identify cycles. This is commonly called **trial deletion**. It is not accurate to label those steps “tri-color marking.”

```python verified
import gc
import weakref

class Node:
    def __init__(self) -> None:
        self.link: Node | None = None

node = Node()
node.link = node
reference = weakref.ref(node)
del node
collected = gc.collect()
assert collected >= 1
assert reference() is None
```

Collection scheduling and generations are version-specific. CPython 3.14 introduced incremental collection changes, and exact generation APIs have changed even within maintenance releases. Consult the documentation for the exact interpreter rather than memorizing one generational diagram.

Avoid globally disabling GC without a `try/finally` restoration policy. `gc.collect()` returns implementation- and workload-dependent counts, so tests should prove the required object-lifetime property rather than a universal exact count.
