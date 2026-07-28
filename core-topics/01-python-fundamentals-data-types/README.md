# Module 01: Python Fundamentals & Data Types

## Overview & Mental Model
Python is a dynamically-typed, strongly-typed language that uses a **Pass-by-Object-Reference** execution model. Understanding how Python handles object identity, immutability, and variable binding is essential for writing bug-free code and answering fundamental interview questions.

---

## Key Concepts

### 1. Variables, Names & Objects
In Python, variables are not typed memory locations (like in C/C++); they are **names bound to objects in memory**.
- **Object Identity (`id()`)**: The memory address of the C `PyObject` structure.
- **Type (`type()`)**: Stored within the object structure, not the variable name.
- **Reference Count**: The number of references pointing to the `PyObject`.

```
Variable Name          PyObject Structure
  [ x ] -------------> +-----------------------+
                       | ob_refcnt : 1         |
  [ y ] -------------> | ob_type   : int       |
                       | ob_ival   : 100       |
                       +-----------------------+
```

### 2. Pass-by-Object-Reference (Call-by-Sharing)
When passing an argument to a function:
- The function receives a copy of the reference pointing to the object.
- **If the object is mutable** (`list`, `dict`, `set`), modifications inside the function mutate the original object in place.
- **If the object is immutable** (`int`, `float`, `str`, `tuple`), reassignment creates a new object and updates the local variable binding without altering the original.

### 3. Immutability vs Mutability
| Type | Immutable / Mutable | Memory Behavior on Change |
|---|---|---|
| `int`, `float`, `bool` | Immutable | Creates new object |
| `str`, `bytes` | Immutable | Creates new object |
| `tuple`, `frozenset` | Immutable | Creates new object (though tuple elements can point to mutable objects!) |
| `list`, `dict`, `set` | Mutable | Modifies existing memory buffer in place |

### 4. Small Integer Cache & String Interning
- **Small Integers**: CPython pre-allocates integer objects in the range `[-5, 256]` during interpreter startup. References to integers in this range always point to the same cached `PyLongObject`.
- **String Interning**: Identifiers and string literals matching Python naming rules are automatically interned into an internal dictionary via `sys.intern()`, allowing $O(1)$ identity comparisons (`a is b`).

---

## Common Interview Traps
1. **Confusing `==` with `is`**:
   - `==` checks **value equality** (invokes `__eq__`).
   - `is` checks **object identity** (compares memory addresses `id(a) == id(b)`).
2. **Mutating Tuples**:
   - A tuple itself is immutable (its array of pointers cannot change size or re-point), but if it contains a `list`, the list *can* be mutated: `t = ([1, 2], 3); t[0].append(3)`.
