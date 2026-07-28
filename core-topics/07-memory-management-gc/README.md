# Module 07: Memory Management & Garbage Collection

## Overview & Mental Model
CPython uses a hybrid memory management model combining **Reference Counting** for immediate deallocation with a **Generational Garbage Collector** to sweep unreachable cyclic references.

---

## 1. Reference Counting (`ob_refcnt`)
Every `PyObject` contains an internal reference counter field (`ob_refcnt`).
- **Increments**: Variable assignment (`a = obj`), passing to function, storing in list/dict.
- **Decrements**: Variable reassignment, leaving scope, explicit `del` command, removal from container.
- **Deallocation**: When `ob_refcnt == 0`, CPython immediately frees the object's memory buffer.

```python
import sys
x = [1, 2, 3]
print(sys.getrefcount(x))  # Prints refcount + 1 (temporary arg reference)
```

---

## 2. Generational Cyclic Garbage Collector
Reference counting fails to free **cyclic references**:

```python
a = []
b = []
a.append(b)
b.append(a)
del a
del b
# Ref counts for both are 1, but objects are unreachable from root namespace!
```

To resolve this, CPython maintains a cyclic GC operating across 3 generations:
- **Generation 0**: Newly allocated container objects (`list`, `dict`, `set`, `tuple`, custom objects).
- **Generation 1**: Objects surviving one Gen 0 collection cycle.
- **Generation 2**: Long-lived objects surviving multiple collections.

### Tri-Color Marking Algorithm
The cyclic GC inspects container references, subtracts internal tuple/list pointer references (`gc_refs`), and identifies unreachable rings where remaining `gc_refs == 0`.

---

## 3. Weak References (`weakref` module)
A weak reference points to an object without incrementing its `ob_refcnt`. If the only remaining references to an object are weak references, the object is deallocated immediately.

```python
import weakref

class Node:
    pass

n = Node()
r = weakref.ref(n)
print(r())  # <__main__.Node object at 0x...>
del n
print(r())  # None! Object deallocated.
```
