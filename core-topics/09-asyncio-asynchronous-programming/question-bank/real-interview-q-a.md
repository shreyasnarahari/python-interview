# Topic 09 — Real Interview Questions & Answers

### Company Tags: Google, Cloudflare, Netflix

#### Q1 [Cloudflare]: Write an async rate limiter class `AsyncRateLimiter(max_rate, time_period)` using `asyncio.Semaphore` or token bucket.
```python
import asyncio
import time

class AsyncRateLimiter:
    def __init__(self, max_calls: int, period: float):
        self.max_calls = max_calls
        self.period = period
        self.timestamps = []
        self.lock = asyncio.Lock()

    async def acquire(self):
        async with self.lock:
            now = time.time()
            # Clean expired timestamps
            self.timestamps = [t for t in self.timestamps if now - t < self.period]
            if len(self.timestamps) >= self.max_calls:
                sleep_time = self.period - (now - self.timestamps[0])
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                now = time.time()
                self.timestamps = [t for t in self.timestamps if now - t < self.period]
            self.timestamps.append(time.time())

# Verification
async def test_limiter():
    limiter = AsyncRateLimiter(max_calls=2, period=0.5)
    await limiter.acquire()
    await limiter.acquire()
    print("Acquired 2 tokens successfully")

if __name__ == "__main__":
    asyncio.run(test_limiter())
```
