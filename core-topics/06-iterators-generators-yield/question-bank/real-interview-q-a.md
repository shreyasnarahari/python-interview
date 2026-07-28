# Topic 06 — Real Interview Questions & Answers

### Company Tags: Amazon, Databricks

#### Q1 [Databricks]: Write a generator function `chunk_generator(iterable, chunk_size)` that yields chunks of `chunk_size` from an arbitrary stream in $O(1)$ memory overhead.
```python
def chunk_generator(iterable, chunk_size):
    it = iter(iterable)
    while True:
        chunk = []
        for _ in range(chunk_size):
            try:
                chunk.append(next(it))
            except StopIteration:
                if chunk:
                    yield chunk
                return
        yield chunk

# Verification
data = range(10)
chunks = list(chunk_generator(data, 3))
assert chunks == [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9]]
```
