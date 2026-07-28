# Module 06: Iterators, Generators & Yield

## Overview & Mental Model
Python's iteration model allows streaming large datasets with **$O(1)$ auxiliary memory overhead**. Understanding the Iteration Protocol (`__iter__`, `__next__`), generators (`yield`), and `yield from` mechanics is vital for processing data pipelines and high-throughput backend applications.

---

## 1. The Iteration Protocol
An object is **iterable** if it implements `__iter__()` returning an **iterator**.
An object is an **iterator** if it implements:
1. `__iter__()` returning `self`.
2. `__next__()` returning the next element or raising `StopIteration`.

```
  [ Iterable ] -- __iter__() --> [ Iterator ] -- __next__() --> Element / StopIteration
```

---

## 2. Generators & `yield` Mechanics
A generator is a function containing one or more `yield` statements.
When invoked, it does **not execute immediately**; instead, it returns a `generator` object implementing the iterator protocol.

```python
def count_up_to(max_val):
    count = 1
    while count <= max_val:
        yield count
        count += 1
```

### State Machine Execution Flow
1. Calling `next(gen)` resumes execution up to the next `yield` statement.
2. The current local variables, stack pointer, and instruction address are suspended in a C `PyFrameObject`.
3. The value next to `yield` is returned to the caller.
4. When function execution reaches the end, `StopIteration` is raised automatically.

---

## 3. Sub-Generator Delegation: `yield from`
`yield from iterable` delegates iteration control directly to a sub-generator or iterable, establishing a transparent bi-directional channel for `.send()`, `.throw()`, and return values.

```python
def sub_gen():
    yield 'A'
    yield 'B'
    return 42

def main_gen():
    result = yield from sub_gen()
    print(f"Sub-gen returned: {result}")

g = main_gen()
print(next(g))  # 'A'
print(next(g))  # 'B'
# Prints "Sub-gen returned: 42" and raises StopIteration
```
