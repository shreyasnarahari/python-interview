# Topic 01 — Medium Questions

### Q1: Explain Python's Small Integer Caching mechanism.
**Answer**:
CPython pre-allocates an array of `PyLongObject` instances for integers in the range `-5` to `256` during startup. Whenever an integer in this range is created, CPython returns a reference to the existing singleton object.

```python
a = 100
b = 100
print(a is b) # True (points to same small integer object)

x = 1000
y = 1000
print(x is y) # False (creates separate PyLongObject instances)
```

---

### Q2: What happens when you execute `a += [4]` vs `a = a + [4]` on a list?
**Answer**:
- `a += [4]` invokes `__iadd__()`, which **mutates the existing list in place**. Any other variable referencing `a` will see the change.
- `a = a + [4]` invokes `__add__()`, which **creates a brand new list object** and rebinds the variable name `a`.

```python
x = [1, 2]
y = x
x += [3]
print(x, y)  # [1, 2, 3], [1, 2, 3] (mutated in place)

x = [1, 2]
y = x
x = x + [3]
print(x, y)  # [1, 2, 3], [1, 2] (y still points to old list)
```
