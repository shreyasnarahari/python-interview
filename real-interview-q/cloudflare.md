# Cloudflare / Network Infrastructure — Edge & Async Processing

## Company Focus & Interview Philosophy
Cloudflare focuses on **edge workers**, **socket I/O performance**, **network protocol parsing**, and **asyncio event loop optimization**.

---

## Question 1: Async Token Bucket Rate Limiter (Asyncio & Locks)
**Difficulty**: Hard  
**Round**: Edge Proxy & Networking  

### Question
Implement an asynchronous Token Bucket rate limiter `AsyncTokenBucket(rate, capacity)` using `asyncio.Lock` and `asyncio.sleep`.

### Detailed Technical Explanation
A Token Bucket holds up to `capacity` tokens, continuously refilling at `rate` tokens per second. When a request comes in (`acquire()`), it consumes 1 token. If the bucket is empty, it calculates exact sleep time until the next token refills and waits asynchronously without blocking the event loop.

### Verified Solution
```python
import asyncio
import time

class AsyncTokenBucket:
    def __init__(self, rate: float, capacity: float):
        self.rate = rate  # Tokens refilled per second
        self.capacity = capacity  # Maximum bucket capacity
        self.tokens = capacity
        self.last_refill = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self.lock:
            while True:
                now = time.monotonic()
                elapsed = now - self.last_refill
                # Refill tokens based on elapsed time
                self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
                self.last_refill = now

                if self.tokens >= 1.0:
                    self.tokens -= 1.0
                    return

                # Calculate sleep duration until next token is generated
                wait_time = (1.0 - self.tokens) / self.rate
                await asyncio.sleep(wait_time)

# Verification Tests
async def test_bucket():
    bucket = AsyncTokenBucket(rate=10, capacity=2)  # 10 tokens/sec, max 2
    await bucket.acquire()
    await bucket.acquire()
    print("Tokens acquired")

asyncio.run(test_bucket())
```
