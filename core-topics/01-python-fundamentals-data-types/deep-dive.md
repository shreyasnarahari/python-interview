# Deep-Dive: Python Fundamentals & Data Types

## 1. Executive Summary & Core Philosophy
Python is a dynamically-typed, strongly-typed, object-oriented language. Unlike languages such as C++ or Java where variables are typed memory locations, in Python **variables are merely reference labels (pointers) bound to objects in memory**.

Everything in Python is an object (`PyObject`), including integers, strings, functions, and classes.

---

## 2. CPython Object Architecture (`PyObject`)
In CPython (the standard C implementation of Python), every object lives on the heap and contains at minimum a standard header defined in C:

```c
typedef struct _object {
    _PyObject_HEAD_EXTRA
    Py_ssize_t ob_refcnt;         /* Reference count for memory management */
    struct _typeobject *ob_type;  /* Pointer to type descriptor object */
} PyObject;
```

- `ob_refcnt`: Tracks how many active references point to this object. When it hits zero, memory is freed immediately.
- `ob_type`: Points to the object's type structure (e.g., `PyLong_Type`, `PyUnicode_Type`), which determines available methods, operators, and byte size.

For variable-sized objects (like `list`, `str`, `bytes`, `tuple`), CPython uses `PyVarObject`, which adds an `ob_size` field:
```c
typedef struct {
    PyObject ob_base;
    Py_ssize_t ob_size; /* Number of items in variable-size object */
} PyVarObject;
```

---

## 3. Variable Binding & Pass-by-Object-Reference
Python strictly uses **Pass-by-Object-Reference** (also known as Call-by-Sharing).

### How Parameter Passing Works
When an argument is passed to a function, the function parameter receives a copy of the memory pointer pointing to the existing `PyObject`.

```python
def modify_ref(val):
    val = val + 1  # Rebinds local name 'val' to a new PyLongObject(11)

x = 10
modify_ref(x)
print(x)  # Output: 10 (Original binding unchanged)
```

- **Immutable Objects** (`int`, `float`, `str`, `tuple`, `bytes`, `frozenset`): Cannot be modified in place. Operations that appear to modify them actually return a newly created object. Rebinding inside a function leaves the caller's reference pointing to the old object.
- **Mutable Objects** (`list`, `dict`, `set`, custom classes): Can be modified in place. Mutating operations (e.g., `.append()`, `dict[key] = val`) alter the memory buffer directly, affecting all callers holding references to that object.

---

## 4. In-Depth Data Type Internals

### A. Integers (`int` / `PyLongObject`)
In Python 3, integers have **arbitrary precision** (unbounded size, constrained only by available RAM).
- Representation: Represented as an array of 30-bit digits (`digit` unsigned integers in C).
- **Small Integer Cache**: During interpreter initialization, CPython pre-allocates an array of `PyLongObject` singletons for integers in the range `[-5, 256]`.
  ```python
  a = 256
  b = 256
  print(a is b)  # True (points to global cached singleton)

  x = 257
  y = 257
  print(x is y)  # False (allocates separate PyLongObject instances)
  ```

### B. Strings (`str` / `PyUnicodeObject`)
Python 3 strings are immutable sequences of Unicode code points (PEP 393 - Flexible String Representation):
- **Storage Optimization**: Depending on the max character code point in the string, CPython chooses the compact encoding:
  1. ASCII / Latin-1 (1 byte per char)
  2. UCS-2 (2 bytes per char)
  3. UCS-4 (4 bytes per char)
- **String Interning**: String literals that resemble valid Python identifiers are automatically **interned**. Interned strings share identical memory addresses (`id()`), allowing instant $O(1)$ pointer comparison (`is`) instead of $O(N)$ string character matching.
  ```python
  import sys
  s1 = sys.intern("custom_identifier_name")
  s2 = sys.intern("custom_identifier_name")
  print(s1 is s2)  # True
  ```

### C. Floating Point Numbers (`float` / `PyFloatObject`)
Represented internally as C double-precision floating-point numbers (IEEE 754, 64-bit).
- Float Gotcha: Binary representation limitations cause precision rounding artifacts:
  ```python
  print(0.1 + 0.2)  # 0.30000000000000004
  print(0.1 + 0.2 == 0.3)  # False! Use math.isclose(0.1 + 0.2, 0.3)
  ```

---

## 5. Equality (`==`) vs Identity (`is`)
| Operator | Function Called | Description |
|---|---|---|
| `==` | `__eq__()` | Evaluates whether two objects have **equivalent value contents**. |
| `is` | Pointer check (`id(a) == id(b)`) | Evaluates whether two variable names point to the **exact same memory address**. |

```python
list1 = [1, 2, 3]
list2 = [1, 2, 3]
print(list1 == list2)  # True (values are equal)
print(list1 is list2)  # False (distinct memory locations)
```

---

## 6. The Default Mutable Argument Trap
Default parameter values in Python are evaluated **once when the function definition is executed**, NOT on each call.

```python
# ANTI-PATTERN:
def add_item(item, target=[]):
    target.append(item)
    return target

print(add_item(1))  # [1]
print(add_item(2))  # [1, 2] -- Unexpected shared state!

# CORRECT PATTERN:
def add_item(item, target=None):
    if target is None:
        target = []
    target.append(item)
    return target
```

---

## 7. Master Cheat Sheet: Truthiness & Immutability
- **Falsy Values**: `None`, `False`, `0`, `0.0`, `""`, `()`, `[]`, `{}`, `set()`, `range(0)`.
- **Everything else** is Truthy.
- **Hashability Rule**: An object is hashable (usable as a dict key or set item) if it has a `__hash__()` method that never changes during its lifetime and can be compared via `__eq__()`. Immutable built-in types (`int`, `str`, `tuple` containing hashable elements) are hashable; mutable types (`list`, `dict`, `set`) are NOT.
