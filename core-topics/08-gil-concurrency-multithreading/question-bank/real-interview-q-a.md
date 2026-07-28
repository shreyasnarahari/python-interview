# Topic 08 — Real Interview Questions & Answers

### Company Tags: Google, Uber, OpenAI

#### Q1 [Uber]: Implement a parallel CPU computation pipeline using `concurrent.futures.ProcessPoolExecutor` to compute square roots of numbers.
```python
from concurrent.futures import ProcessPoolExecutor
import math

def compute_square_root(n):
    return math.sqrt(n)

def parallel_compute(numbers):
    with ProcessPoolExecutor() as executor:
        results = list(executor.map(compute_square_root, numbers))
    return results

# Verification
if __name__ == "__main__":
    nums = [4, 9, 16, 25]
    assert parallel_compute(nums) == [2.0, 3.0, 4.0, 5.0]
```
