# Topic 06 — Easy Questions

### Q1: What is the main advantage of using a generator over a list comprehension?
**Answer**:
Generators evaluate items **lazily on demand** ($O(1)$ memory usage), whereas list comprehensions compute and allocate all elements in memory simultaneously ($O(N)$ memory usage).

---

### Q2: What exception signals the completion of an iterator?
**Answer**:
`StopIteration`. A standard `for` loop catches `StopIteration` internally to terminate iteration cleanly.
