# Memory and the buffer protocol

**Category: Python buffer protocol with CPython-visible lifetime effects.** `memoryview` exposes an object's buffer without copying the underlying payload. Creating a view or a view slice still creates a Python view object.

```python verified
packet = bytearray(b"abcdef")
view = memoryview(packet)
header = view[:2]
assert header.obj is packet
packet[0] = ord("z")
assert bytes(header) == b"zb"
```

“Zero-copy” therefore describes payload data movement, not zero allocation or zero cost. Converting a view back to `bytes` copies the viewed bytes.

Views keep the exporter alive and can prevent resizing a `bytearray` while exported views exist. Define ownership and release views when necessary. The buffer protocol supports many objects and formats; not every view is one-dimensional, contiguous, or directly convertible to every desired format.

Use `tracemalloc` for Python allocator traces and measure complete application memory when native buffers matter. `__slots__` may reduce per-instance storage, but actual savings depend on base classes, weak references, version, and workload.
