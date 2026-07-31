# Deep-Dive: Iterators, Generators & Yield

## 1. Executive Summary & Core Philosophy
Python's iteration system provides **$O(1)$ memory streaming** for processing large data pipelines. Instead of loading an entire dataset into memory simultaneously, iterators compute and yield elements lazily on demand.

---

## 2. The Iteration Protocol

An object is **Iterable** if it implements `__iter__()` returning an Iterator.
An object is an **Iterator** if it implements:
1. `__iter__()` returning `self`.
2. `__next__()` returning the next item or raising `StopIteration` when exhausted.

```
  [ Iterable ] --- __iter__() ---> [ Iterator ] --- __next__() ---> Item / StopIteration
```

### Manual Custom Iterator
```python
class CountDown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        val = self.current
        self.current -= 1
        return val
```

---

## 3. Generators & `yield` Mechanics

A generator is a function containing one or more `yield` statements. Calling a generator function does **NOT execute code immediately**; instead, it returns a generator iterator object (`PyGenObject`).

```python
def fibonacci(limit):
    a, b = 0, 1
    count = 0
    while count < limit:
        yield a
        a, b = b, a + b
        count += 1
```

### State Suspension in `PyFrameObject`
1. When `next(gen)` is called, execution enters or resumes inside the generator.
2. When execution reaches `yield val`, execution halts immediately.
3. The CPython evaluation frame (`PyFrameObject`), instruction pointer, and stack frame local variables are suspended in memory.
4. The yielded value `val` is returned to the caller.
5. On the next `next(gen)` call, execution resumes at the exact instruction line immediately following `yield`.

---

## 4. Coroutine Generator Methods: `.send()`, `.throw()`, `.close()`

Generators can act as bidirectional data consumers:

- `gen.send(value)`: Resumes generator execution and passes `value` into the generator function as the result of the `yield` expression.
- `gen.throw(type, val)`: Raises an exception inside the generator at the suspended `yield` line.
- `gen.close()`: Raises `GeneratorExit` inside the generator to trigger cleanup.

```python
def accumulator():
    total = 0
    while True:
        value = yield total  # Yields current total, receives new input value
        if value is None:
            break
        total += value

gen = accumulator()
print(next(gen))       # 0 (Priming the generator up to first yield)
print(gen.send(10))    # 10
print(gen.send(20))    # 30
gen.close()
```

---

## 5. Sub-Generator Delegation: `yield from`

`yield from iterable` delegates iteration control directly to a sub-generator or iterable:
1. Transparently yields all values from the sub-generator.
2. Establishes a direct bidirectional channel for `.send()`, `.throw()`, and `.close()`.
3. Catches and captures the `return` value of the sub-generator.

```python
def sub_generator():
    yield 'A'
    yield 'B'
    return "SUB_GEN_DONE"

def main_generator():
    result = yield from sub_generator()
    print("Return value from sub_gen:", result)
    yield 'C'

g = main_generator()
print(next(g))  # 'A'
print(next(g))  # 'B'
print(next(g))  # Prints "Return value from sub_gen: SUB_GEN_DONE", yields 'C'
```
