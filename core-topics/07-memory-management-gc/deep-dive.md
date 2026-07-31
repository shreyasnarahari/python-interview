# Deep-Dive: Memory Management & Garbage Collection

## 1. Executive Summary & Core Philosophy
CPython uses a hybrid memory management model:
1. **Reference Counting**: Primary mechanism for immediate deterministic deallocation when an object's reference count drops to zero.
2. **Generational Cyclic Garbage Collector**: Secondary mechanism designed specifically to detect and reclaim unreachable cyclic references.
3. **PyMalloc Allocator**: Custom memory allocator managing small allocations ($\le 512$ bytes) to bypass OS `malloc()` overhead and fragmentation.

---

## 2. PyMalloc Architecture

To prevent heap fragmentation for millions of small Python objects, CPython bypasses OS `malloc()` for allocations $\le 512$ bytes using a 3-tier memory hierarchy:

```
+-------------------------------------------------------+
|                    Arena (256 KB)                     |
| +-------------------+ +-------------------+           |
| |    Pool (4 KB)    | |    Pool (4 KB)    |  ...      |
| | [Block][Block]... | | [Block][Block]... |           |
| +-------------------+ +-------------------+           |
+-------------------------------------------------------+
```

- **Arenas**: 256 KB contiguous memory chunks allocated directly via OS `malloc()`.
- **Pools**: 4 KB subdivisions within Arenas dedicated to a specific size class (e.g., 16-byte pool, 32-byte pool).
- **Blocks**: Individual memory slots allocated for Python objects.

---

## 3. Reference Counting (`ob_refcnt`)

Every `PyObject` contains an internal integer counter `ob_refcnt`.

### Reference Increment / Decrement Triggers
- **Increments (`+1`)**:
  - Variable assignment (`a = obj`)
  - Appending to a collection (`lst.append(obj)`)
  - Passing as a function argument
- **Decrements (`-1`)**:
  - Name goes out of scope
  - Variable reassignment (`a = None`)
  - Removal from collection (`lst.remove(obj)`)
  - Explicit deletion (`del a`)

When `ob_refcnt` hits `0`, CPython immediately invokes the object's deallocator function (`tp_dealloc`) and frees the memory slot.

```python
import sys
x = [1, 2, 3]
print(sys.getrefcount(x) - 1)  # Subtract 1 for sys.getrefcount()'s temporary arg reference
```

---

## 4. The Generational Cyclic Garbage Collector

Reference counting **fails to detect cyclic references**:

```python
node1 = {}
node2 = {}
node1["next"] = node2
node2["prev"] = node1

del node1
del node2
# Ref counts for node1 and node2 remain at 1, but both are completely unreachable!
```

To solve this, CPython runs a cyclic GC operating across 3 generations:

### The 3 Generations
- **Generation 0**: Contains newly allocated container objects. Scanned frequently.
- **Generation 1**: Objects that survive a Gen 0 garbage collection sweep.
- **Generation 2**: Long-lived objects that survive Gen 1 collection sweeps. Scanned least frequently.

### Tri-Color Marking Algorithm
During a collection cycle:
1. The GC isolates container objects (`list`, `dict`, `set`, `tuple`, custom instances).
2. It makes a copy of each object's `ob_refcnt` (`gc_refs`).
3. It iterates through all container pointers and decrements `gc_refs` for internal references.
4. Any object whose `gc_refs` reaches 0 is isolated into an **unreachable candidate pool**.
5. Objects verified as unreachable are deallocated.

---

## 5. Weak References (`weakref` module)

A **Weak Reference** (`weakref.ref(obj)`) allows referencing an object without incrementing its `ob_refcnt`. If the only remaining references to an object are weak references, CPython deallocates the object immediately.

### WeakValueDictionary Use Case (In-Memory Cache)
```python
import weakref
import gc

class LargeDataObject:
    def __init__(self, data_id):
        self.data_id = data_id

cache = weakref.WeakValueDictionary()

obj1 = LargeDataObject(101)
cache["item101"] = obj1

print("item101" in cache)  # True

del obj1
gc.collect()

print("item101" in cache)  # False! Automatically evicted when obj1 was deallocated.
```
