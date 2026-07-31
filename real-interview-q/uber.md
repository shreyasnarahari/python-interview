# Uber / Lyft — Distributed Systems & Microservices Questions

## Company Focus & Interview Philosophy
Uber relies heavily on Python for geospatial processing, microservice routing, dispatch engines, and infrastructure tools. Interviewers focus on **thread-safe state synchronization**, **multiprocessing IPC**, **geospatial indexing**, and **rate limiting algorithms**.

---

## Question 1: Thread-Safe Sliding Window Rate Limiter (Concurrency & Locks)
**Difficulty**: Hard  
**Round**: Microservice Gateway & Security  

### Question
Design a thread-safe sliding window rate limiter class `SlidingWindowRateLimiter(max_requests, window_seconds)` that restricts client requests using `threading.Lock`.

### Detailed Technical Explanation
A sliding window rate limiter tracks exact timestamps of recent client requests. When a request arrives, timestamps older than `now - window_seconds` are pruned. If remaining request count is $< \text{max\_requests}$, the request is allowed and timestamp added. `threading.Lock` protects the timestamps list from race conditions across concurrent OS threads.

### Verified Solution
```python
import time
import threading

class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int, window_seconds: float):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.timestamps: list[float] = []
        self.lock = threading.Lock()

    def allow_request(self) -> bool:
        now = time.time()
        with self.lock:
            # Filter expired timestamps
            self.timestamps = [t for t in self.timestamps if now - t < self.window_seconds]
            if len(self.timestamps) < self.max_requests:
                self.timestamps.append(now)
                return True
            return False

# Verification Tests
limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=0.5)
assert limiter.allow_request() is True
assert limiter.allow_request() is True
assert limiter.allow_request() is False  # 3rd request blocked
```

---

## Question 2: Parallel Computation Pipeline via ProcessPoolExecutor (Multiprocessing & GIL)
**Difficulty**: Intermediate  
**Round**: Systems Performance  

### Question
Write a function `parallel_process_geohashes(geohashes)` that processes heavy CPU calculations across multiple CPU cores using `concurrent.futures.ProcessPoolExecutor`, bypassing CPython's GIL.

### Detailed Technical Explanation
Because Python's GIL prevents multi-threaded CPU-bound execution, `ProcessPoolExecutor` forks/spawns separate OS Python processes. Each child process runs its own independent CPython interpreter and memory space, achieving true multi-core parallel speedups.

### Verified Solution
```python
from concurrent.futures import ProcessPoolExecutor
import hashlib

def compute_heavy_hash(geohash: str) -> str:
    """CPU-bound hashing function."""
    result = geohash.encode('utf-8')
    for _ in range(10_000):
        result = hashlib.sha256(result).digest()
    return result.hex()

def parallel_process_geohashes(geohashes: list[str]) -> list[str]:
    """Execute CPU-bound processing across process pool."""
    with ProcessPoolExecutor() as executor:
        results = list(executor.map(compute_heavy_hash, geohashes))
    return results

# Verification Tests
if __name__ == "__main__":
    inputs = [f"geo_{i}" for i in range(4)]
    outputs = parallel_process_geohashes(inputs)
    assert len(outputs) == 4
```
