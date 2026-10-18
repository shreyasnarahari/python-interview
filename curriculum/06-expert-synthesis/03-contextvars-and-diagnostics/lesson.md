# Context variables and diagnostics

**Category: Python execution context and observability.** A `ContextVar` carries execution-local state such as a request ID. Ordinary synchronous calls and awaited coroutines observe the active context without passing the ID through every function signature.

```python verified
from contextvars import ContextVar

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
token = request_id.set("request-7")
try:
    assert request_id.get() == "request-7"
finally:
    request_id.reset(token)
assert request_id.get() is None
```

`set` returns a `Token`. Resetting that token in `finally` restores the previous value on normal return and during exceptions. Nested scopes therefore compose, and tests can assert that no context leaked. Reset the token in the same `Context` where it was created.

Each asyncio task receives a copy of the context active when the task is created. A child's later `set` does not overwrite its parent's value, and sibling tasks can bind different IDs. The copy is not a deep copy of mutable objects stored in the context; prefer small immutable values.

Thread behavior depends on the API. A raw `loop.run_in_executor(...)` call does **not** automatically propagate the caller's context. Use `contextvars.copy_context()` and `context.run(...)` when explicit propagation is required. `asyncio.to_thread(...)` is different: it runs the function in a copied current context. Neither fact should be generalized to every custom thread or executor implementation; document and test the boundary being used.

Diagnostics should combine the correlation ID, a safe message, structured fields, and an exception category. Redact sensitive keys such as `authorization`, `password`, and `token`. Also replace known secret values in messages and non-sensitive fields, because an error like `invalid token s3cr3t` otherwise leaks the value again. Over-redaction is safer than treating diagnostic output as trusted merely because it is structured.

Context variables are not a substitute for explicit business arguments, security boundaries, or global configuration. Keep the active scope small and verify cleanup after failure, cancellation, and concurrent execution.
