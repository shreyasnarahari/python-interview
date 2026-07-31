# OpenAI / AI Labs — Python & AI Infrastructure Questions

## Company Focus & Interview Philosophy
OpenAI and AI infrastructure labs test Python developers on **streaming generators (`yield`)**, **async token pipelines**, **Pydantic schema validation**, and **C-extension / GPU host memory management**.

---

## Question 1: Async Token Streaming Generator with Backpressure (Asyncio & Generators)
**Difficulty**: Hard  
**Round**: LLM Infrastructure & API Serving  

### Question
Write an asynchronous generator `async_token_stream(prompt)` that simulates streaming token generation from an LLM server, applying an `asyncio.Queue` backpressure limit so fast producers do not overflow slow HTTP consumers.

### Detailed Technical Explanation
LLM inference servers stream tokens incrementally over Server-Sent Events (SSE) or WebSockets. Combining `async def` with `yield` creates an **Async Generator** (`async for token in stream:`). Bounded `asyncio.Queue(maxsize=K)` enforces backpressure: if the consumer is slow, `await queue.put()` pauses token generation until buffer space opens up.

### Verified Solution
```python
import asyncio
from typing import AsyncGenerator

async def llm_token_producer(queue: asyncio.Queue, prompt: str):
    """Simulates background model token generation into bounded queue."""
    tokens = [f"Token_{i}" for i in range(5)]
    for token in tokens:
        await queue.put(token)  # Blocks if queue is full (Backpressure)
        await asyncio.sleep(0.01)
    await queue.put(None)  # Sentinel shutdown signal

async def stream_llm_response(prompt: str) -> AsyncGenerator[str, None]:
    """Async generator consumer yielding tokens lazily."""
    queue = asyncio.Queue(maxsize=2)
    # Schedule background model producer task
    producer_task = asyncio.create_task(llm_token_producer(queue, prompt))
    
    while True:
        token = await queue.get()
        if token is None:
            break
        yield token
        queue.task_done()
    
    await producer_task

# Verification Tests
async def test_streaming():
    received = []
    async for token in stream_llm_response("Explain GIL"):
        received.append(token)
    return received

tokens_collected = asyncio.run(test_streaming())
assert len(tokens_collected) == 5
assert tokens_collected[0] == "Token_0"
```

---

## Question 2: Runtime Schema Validation Engine (Metaprogramming & Type Hints)
**Difficulty**: Intermediate  
**Round**: API Gateway & Tooling  

### Question
Implement a runtime type validation decorator `@validate_schema` that inspects type annotations on a function and validates incoming positional arguments at call time, raising a `TypeError` on mismatch.

### Detailed Technical Explanation
Functions store parameter type hints in `func.__annotations__`. Using `inspect.signature(func).bind(*args, **kwargs)` maps runtime arguments to their parameter names, allowing type checks via `isinstance()`.

### Verified Solution
```python
import functools
import inspect
from typing import Callable, Any

def validate_schema(func: Callable) -> Callable:
    sig = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()

        for param_name, value in bound.arguments.items():
            if param_name in func.__annotations__:
                expected_type = func.__annotations__[param_name]
                if not isinstance(value, expected_type):
                    raise TypeError(
                        f"Argument '{param_name}' must be of type {expected_type.__name__}, "
                        f"got {type(value).__name__}"
                    )
        return func(*args, **kwargs)

    return wrapper

# Verification Tests
@validate_schema
def generate_completion(prompt: str, max_tokens: int) -> str:
    return f"Response for {prompt}"

assert generate_completion("Hello", 50) == "Response for Hello"

try:
    generate_completion("Hello", "fifty")  # Should fail type check
    assert False, "Should have raised TypeError"
except TypeError as e:
    assert "max_tokens" in str(e)
```
