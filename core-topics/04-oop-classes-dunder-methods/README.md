# Module 04: OOP, Classes & Dunder Methods

## Overview & Mental Model
Python's Object-Oriented Programming (OOP) model relies on **dynamic dispatch** via dunder (double underscore) methods. Understanding inheritance, Method Resolution Order (MRO), instance initialization (`__new__` vs `__init__`), and `__slots__` memory optimization is essential for advanced Python interviews.

---

## Key Concepts

### 1. Object Construction: `__new__` vs `__init__`
- `__new__(cls, *args, **kwargs)`: The **actual creator** of the instance. A static method that allocates and returns a new object instance in memory.
- `__init__(self, *args, **kwargs)`: The **initializer**. Receives the newly created instance (`self`) returned by `__new__` and sets up instance attributes.

```
          cls
           |
     [ __new__ ]  ===> Allocates PyObject in RAM & returns instance
           |
        instance
           |
    [ __init__ ]  ===> Initializes instance attributes (self.x = ...)
```

### 2. Method Resolution Order (MRO) & C3 Linearization
When multiple inheritance is used, Python determines which parent method to invoke using **C3 Linearization**.
To view a class's MRO array:
```python
print(MyClass.__mro__)
# or MyClass.mro()
```
- `super()` does not simply call the immediate parent class; it follows the **next class in the MRO array** of the current instance type.

### 3. Essential Dunder Methods
| Dunder Method | Purpose | Triggered By |
|---|---|---|
| `__repr__(self)` | Unambiguous developer string representation | `repr(obj)` or REPL output |
| `__str__(self)` | User-friendly string representation | `str(obj)` or `print(obj)` |
| `__eq__(self, other)` | Value equality | `obj1 == obj2` |
| `__hash__(self)` | Computes hash code for dicts/sets | `hash(obj)` |
| `__call__(self, ...)` | Allows instance to be invoked like a function | `obj()` |
| `__getitem__`, `__setitem__` | Subscript indexing support | `obj[key]` |

### 4. Memory Optimization with `__slots__`
By default, Python instances store attributes in a dynamic `__dict__` hashtable (~104+ bytes overhead per object).
Defining `__slots__ = ('x', 'y')` inside a class:
1. Prevents creation of instance `__dict__`.
2. Stores attribute pointers in a fixed-size C array.
3. Reduces object RAM footprint by ~60–70%.
