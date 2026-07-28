# Topic 03 — Real Interview Questions & Answers

### Company Tags: Google, Amazon

#### Q1 [Google]: Write a function `make_accumulator(initial=0)` that uses a closure to maintain a running tally without using global variables.
```python
def make_accumulator(initial=0):
    total = initial
    def accumulator(amount):
        nonlocal total
        total += amount
        return total
    return accumulator

# Verification
acc = make_accumulator(10)
assert acc(5) == 15
assert acc(10) == 25
```
