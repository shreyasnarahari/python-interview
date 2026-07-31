# Deep-Dive: Built-in Data Structures & Internals

## 1. Executive Summary & Core Philosophy
Python's standard collections—`list`, `tuple`, `dict`, and `set`—are implemented as highly optimized C data structures inside the CPython core engine (`PyListObject`, `PyTupleObject`, `PyDictObject`, `PySetObject`). Mastery of their internal C layouts, memory growth strategies, and asymptotic time complexities is required for high-performance software development and technical interviews.

---

## 2. Python `list` Internals (`PyListObject`)

Contrary to its name, a Python `list` is **not a linked list**; it is an **indexed dynamic array of pointers** (`PyObject**`).

```c
typedef struct {
    PyObject_VAR_HEAD
    PyObject **ob_item;  /* Array of pointers to elements */
    Py_ssize_t allocated; /* Total memory slots allocated */
} PyListObject;
```

```
PyListObject Header
+-----------------------+
| ob_refcnt : 1         |
| ob_type   : PyList_Type
| ob_size   : 3 (len)   |
| allocated : 4 (cap)   |
| ob_item   : ----------> [ Pointer -> PyLongObject(10) ]
+-----------------------+ [ Pointer -> PyUnicodeObject("hello") ]
                          [ Pointer -> PyListObject(...) ]
                          [ NULL (Unused capacity slot) ]
```

### Dynamic Array Growth & Over-Allocation
To avoid calling `realloc()` on every `append()`, CPython overallocates capacity using a non-linear growth formula:

$$\text{new\_allocated} = \text{new\_size} + (\text{new\_size} \gg 3) + (\text{if new\_size} < 9 \text{ then } 3 \text{ else } 6)$$

This over-allocation yields **amortized $O(1)$ time complexity** for `append()`.

### Time Complexity Matrix: `list`
| Operation | Time Complexity | Reason / Mechanism |
|---|---|---|
| Index Access (`lst[i]`) | $O(1)$ | Direct pointer arithmetic offset (`ob_item[i]`) |
| Append (`lst.append(x)`) | $O(1)$ amortized | Appends to pre-allocated buffer |
| Pop Right (`lst.pop()`) | $O(1)$ | Decrements `ob_size` without moving pointers |
| Insert / Pop Left (`lst.insert(0, x)`, `lst.pop(0)`) | $O(N)$ | Requires shifting $N$ pointers in contiguous RAM |
| Search (`x in lst`) | $O(N)$ | Linear scan checking `__eq__` on every item |
| Slice (`lst[a:b]`) | $O(K)$ | Copies $K$ element pointers into a new `PyListObject` |

---

## 3. Python `dict` Internals (`PyDictObject`)

Since Python 3.6 (PEP 468), `dict` is ordered by insertion and uses a **compact array architecture**.

### Old Dict vs Compact Dict Architecture
Prior to Python 3.6, a dict was a single sparse array of 24-byte entries (Hash, Key Pointer, Value Pointer), resulting in significant wasted memory due to empty slots ($~66\%$ empty space).

**Modern Compact Dict Structure**:
1. **Sparse Index Array** (`indices`): An array of small integers (bytes or int16) indexed by hash modulo.
2. **Dense Entries Array** (`entries`): A contiguous C array storing `(hash, key_ptr, value_ptr)` in exact insertion order.

```
Sparse Indices Table (e.g. size 8):
[ -1, 0, -1, 1, -1, -1, -1, -1 ]

Dense Entries Table:
[0] -> Hash: 849203, Key: "name", Value: "Alice"
[1] -> Hash: 192843, Key: "age",  Value: 30
```

### Hash Collision Resolution (Open Addressing)
Python dictionaries do NOT use linked-list chaining for collisions. Instead, they use **Open Addressing with Pseudo-Random Probing**:

$$\text{next\_index} = ((5 \times \text{index}) + 1 + \text{perturb}) \pmod{\text{table\_size}}$$

When the **Load Factor** exceeds $\frac{2}{3}$ ($\approx 66.6\%$), CPython quadruples or doubles the table capacity and re-hashes all keys.

### Time Complexity Matrix: `dict`
| Operation | Time Complexity | Notes |
|---|---|---|
| Lookup (`d[key]`) | $O(1)$ average / $O(N)$ worst | $O(1)$ via hash indexing; $O(N)$ if all keys collide |
| Insertion (`d[key] = val`) | $O(1)$ average / $O(N)$ worst | Triggers table resize if load factor $> 2/3$ |
| Deletion (`del d[key]`) | $O(1)$ average | Replaces slot with a `dummy` tombstone marker |

---

## 4. Python `set` Internals (`PySetObject`)
A `set` is structurally identical to a dictionary, but stores only keys without associated values.
- Uses open addressing hashtables with pseudo-random probing.
- All elements must be **hashable** (immutable values implementing `__hash__()` and `__eq__()`).
- Set operations (`intersection &`, `union |`, `difference -`) run in C-level optimized loops:
  - `s1 & s2`: $O(\min(|s1|, |s2|))$
  - `s1 | s2`: $O(|s1| + |s2|)$

---

## 5. Python `tuple` Internals (`PyTupleObject`)
A `tuple` is an immutable sequence of pointers.
- Cannot be resized; no over-allocation overhead.
- **Freelist Memory Recycling**: To eliminate OS allocation overhead, CPython maintains a free list of up to 2000 unused tuple objects for tuples of size 1 to 20. When a small tuple is garbage collected, its memory block is retained in the free list for instant reuse.

---

## 6. Copying Mechanics: Shallow vs Deep Copy

```python
import copy

original = [[1, 2], [3, 4]]
shallow = copy.copy(original)
deep = copy.deepcopy(original)

original[0].append(99)
print(shallow)  # [[1, 2, 99], [3, 4]] -- Shares nested child references!
print(deep)     # [[1, 2], [3, 4]]     -- Fully independent recursive clone!
```
