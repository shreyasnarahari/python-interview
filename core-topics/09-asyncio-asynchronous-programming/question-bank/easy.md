# Topic 09 — Easy Questions

### Q1: What is the difference between a Coroutine, a Task, and a Future in `asyncio`?
**Answer**:
- **Coroutine**: Function defined with `async def`. Execution is paused when it reaches `await`.
- **Task**: A wrapper around a coroutine scheduled to run on the event loop concurrently.
- **Future**: Low-level object representing an eventual result of an async operation. Tasks inherit from Futures.

---

### Q2: What happens if you call `time.sleep(5)` inside an `async def` function?
**Answer**:
It **blocks the entire single-threaded Event Loop** for 5 seconds! No other async tasks or socket reads can execute during those 5 seconds.
*Fix*: Use `await asyncio.sleep(5)`.
