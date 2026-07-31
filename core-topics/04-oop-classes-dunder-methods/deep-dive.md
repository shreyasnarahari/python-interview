# Deep-Dive: OOP, Classes & Dunder Methods

## 1. Executive Summary & Core Philosophy
Python's Object-Oriented Programming (OOP) model relies on **dynamic dispatch** via dunder (double underscore) magic methods. In Python, classes themselves are objects (`PyTypeObject`), and instance behavior is customized by overriding standard protocol hooks.

---

## 2. Object Instantiation: `__new__` vs `__init__`

Instantiating a class (`obj = MyClass(args)`) triggers a two-stage creation pipeline:

```
          cls (MyClass)
               |
         [ __new__ ]  ===> Allocates PyObject in memory & returns instance
               |
         instance (self)
               |
        [ __init__ ]  ===> Initializes attributes on self (self.x = ...)
```

1. `__new__(cls, *args, **kwargs)`: The **Allocator**. A static method (treated specially by CPython) responsible for allocating and returning the raw object instance in RAM via `super().__new__(cls)`.
2. `__init__(self, *args, **kwargs)`: The **Initializer**. Called ONLY if `__new__` returns an instance of `cls`. It receives the newly created instance as `self` and populates instance attributes.

### Thread-Safe Singleton via `__new__`
```python
import threading

class Singleton:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:  # Double-checked locking
                    cls._instance = super().__new__(cls)
        return cls._instance
```

---

## 3. Method Resolution Order (MRO) & C3 Linearization

When multiple inheritance is used, Python resolves attribute lookups and `super()` calls using **C3 Linearization**.

### C3 Linearization Rules
For a class $C$ with base classes $B_1, B_2, \dots, B_n$:

$$\text{MRO}(C) = [C] + \text{merge}(\text{MRO}(B_1), \text{MRO}(B_2), \dots, \text{MRO}(B_n), [B_1, B_2, \dots, B_n])$$

The `merge` algorithm takes the first head of the lists that does not appear in the tail of any other list. If a class ordering cannot satisfy monotonicity, Python raises `TypeError: Cannot create a consistent method resolution order (MRO)`.

```python
class A:
    def ping(self): print("A")

class B(A):
    def ping(self): print("B"); super().ping()

class C(A):
    def ping(self): print("C"); super().ping()

class D(B, C):
    def ping(self): print("D"); super().ping()

# D.__mro__ -> (D, B, C, A, object)
d = D()
d.ping()  # Prints: D, B, C, A
```
- Note: `super().ping()` inside `B` calls `C.ping()`, NOT `A.ping()`! `super()` follows the MRO of the original calling instance (`D`), not `B`'s parent.

---

## 4. Master Dunder Methods Table

| Dunder Hook | Category | Purpose / Trigger |
|---|---|---|
| `__new__(cls)` | Construction | Allocates object memory |
| `__init__(self)` | Construction | Initializes object instance attributes |
| `__del__(self)` | Destruction | Invoked when `ob_refcnt == 0` (Garbage collection hook) |
| `__repr__(self)` | Representation | Developer debug representation (`repr(obj)`) |
| `__str__(self)` | Representation | Human-readable string representation (`str(obj)`) |
| `__eq__`, `__lt__` | Comparison | Value comparison operators (`==`, `<`) |
| `__hash__(self)` | Hashing | Computes hash code for dict/set lookup |
| `__call__(self)` | Invocation | Allows instance to be invoked as a function (`obj()`) |
| `__getitem__`, `__setitem__` | Container | Key/index subscription (`obj[key]`) |
| `__enter__`, `__exit__` | Context Manager | Resource management (`with obj:`) |

---

## 5. Memory Optimization via `__slots__`

By default, every Python instance dictionary (`__dict__`) allocates a dynamic hashtable to support runtime attribute assignment (~104+ bytes per instance).

Defining `__slots__` in a class:
1. **Suppresses `__dict__` and `__weakref__` creation**.
2. Stores instance attributes in a **fixed-size C array of pointers**.
3. Reduces RAM usage by **~60-70%** for millions of small objects.

```python
class OptimizedPoint:
    __slots__ = ('x', 'y')  # Fixed-size C array descriptor layout

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y

# Memory Comparison:
# Standard class instance: ~150-200 bytes
# __slots__ class instance: ~48-56 bytes
```

---

## 6. Property Descriptors (`@property`)
Properties implement Python's **Descriptor Protocol** (`__get__`, `__set__`, `__delete__`):

```python
class Account:
    def __init__(self, balance: float):
        self._balance = balance

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, value: float):
        if value < 0:
            raise ValueError("Balance cannot be negative")
        self._balance = value
```
