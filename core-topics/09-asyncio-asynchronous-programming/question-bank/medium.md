# Topic 09 — Medium Questions

### Q1: How do you safely run a legacy synchronous blocking function inside an `asyncio` application?
**Answer**:
Use `loop.run_in_executor(executor, func, *args)` (or `asyncio.to_thread(func, *args)` in Python 3.9+). This offloads the blocking execution to a separate thread in a `ThreadPoolExecutor`, preserving event loop responsiveness.

```python
import asyncio
import time

def blocking_io():
    time.sleep(2)  # Sync blocking call
    return "done"

async def main():
    # Runs blocking_io in background thread pool without stalling loop
    result = await asyncio.to_thread(blocking_io)
    print(result)
```
