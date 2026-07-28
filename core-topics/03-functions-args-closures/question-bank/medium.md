# Topic 03 — Medium Questions

### Q1: What is a closure in Python, and what conditions are required for a function to be a closure?
**Answer**:
A closure is an inner function that retains access to variables from its outer enclosing scope even after the outer function has finished executing.
Requirements:
1. Must have a nested function.
2. The nested function must reference a variable defined in the enclosing function.
3. The enclosing function must return the nested function.

---

### Q2: Explain the loop variable capture trap in closures and how to fix it.
**Answer**:
Functions defined in loops bind to the variable name dynamically. When called later, they evaluate the loop variable's final value.

```python
# Problem:
multipliers = [lambda x: x * i for i in range(3)]
print([m(2) for m in multipliers])  # Output: [4, 4, 4]

# Fix 1: Default argument (early binding)
multipliers = [lambda x, i=i: x * i for i in range(3)]
print([m(2) for m in multipliers])  # Output: [0, 2, 4]
```
