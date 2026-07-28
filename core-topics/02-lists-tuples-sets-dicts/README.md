# Module 02: Built-in Data Structures & Internals

## Overview & Mental Model
Python's core collections—`list`, `tuple`, `dict`, and `set`—are highly optimized C structures (`PyListObject`, `PyTupleObject`, `PyDictObject`, `PySetObject`). Deep understanding of their underlying C layout and asymptotic complexity is critical for performance tuning and algorithm interviews.

---

## 1. `list` Internals (`PyListObject`)
A Python `list` is **not** a linked list; it is a **dynamic array of object pointers (`PyObject**`)**.
- **Amortized $O(1)$ Append**: To minimize `realloc()` calls, CPython pre-allocates extra capacity using the allocation formula:
  $$\text{new\_allocated} = \text{new\_size} + (\text{new\_size} \gg 3) + (\text{if new\_size} < 9 \text{ then } 3 \text{ else } 6)$$
- **Operation Complexities**:
  - `append()`, `pop()` (from right): $O(1)$ amortized
  - `insert(0)`, `pop(0)` (from left): $O(N)$ (requires shifting all memory pointers)
  - `in` operator (search): $O(N)$

---

## 2. `dict` Internals (`PyDictObject`)
Since Python 3.6 (PEP 468), dicts use a **compact array layout**:

```
Sparse Indices Array:  [ -1,  0, -1,  1, -1 ]
Entries Array (Dense):
  [0] -> (hash_val, key_ptr, value_ptr)
  [1] -> (hash_val, key_ptr, value_ptr)
```

- **Benefits**:
  1. Reduced memory overhead by ~30–40%.
  2. Preserves **insertion order** deterministically.
- **Hash Collisions**: Handled via **Open Addressing** with pseudo-random probing:
  $$\text{next\_index} = ((5 \times \text{index}) + 1 + \text{perturb}) \pmod{\text{table\_size}}$$

---

## 3. `set` Internals (`PySetObject`)
`set` is implemented similarly to a dictionary, but stores only keys without values.
- `in` operator (lookup): $O(1)$ average time complexity.
- Set operations (`intersection &`, `union |`, `difference -`): Optimized in C loops.

---

## 4. `tuple` Internals (`PyTupleObject`)
Fixed-length C array of pointers.
- Immutable: Cannot append or resize.
- **Memory Efficiency**: CPython recycles freed tuple objects up to size 20 into a free list, avoiding heap allocations when small tuples are created repeatedly.
