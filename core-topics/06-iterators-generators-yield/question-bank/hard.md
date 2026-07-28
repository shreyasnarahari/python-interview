# Topic 06 — Hard Questions

### Q1: Implement a custom iterator class `FibonacciIterator` from scratch (without using `yield`).
**Answer**:
```python
class FibonacciIterator:
    def __init__(self, limit):
        self.limit = limit
        self.count = 0
        self.a, self.b = 0, 1

    def __iter__(self):
        return self

    def __next__(self):
        if self.count >= self.limit:
            raise StopIteration
        val = self.a
        self.a, self.b = self.b, self.a + self.b
        self.count += 1
        return val
```
