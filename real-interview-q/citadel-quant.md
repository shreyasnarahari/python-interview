# Citadel / Quant Finance — Low-Latency & Quantitative Python

## Company Focus & Interview Philosophy
Quantitative finance firms (Citadel, Jane Street, Two Sigma, HRT) test Python engineers on **hardware sympathy**, **CPython GIL bypass**, **C-Extensions & Cython `nogil` blocks**, **zero-copy memory views**, and **vectorized numerical computations**.

---

## Question 1: Zero-Copy Binary Buffer Stream Slicing (Low-Latency I/O)
**Difficulty**: Hard  
**Round**: Low-Latency / HFT Engineering  

### Question
Write a function `process_packet_header(raw_bytes)` that extracts a 64-byte header and payload using Python's `memoryview` protocol without triggering memory allocations.

### Detailed Technical Explanation
In high-frequency trading and low-latency data feeds, creating string or bytes slices (`raw_bytes[:64]`) allocates new `PyBytesObject` heap buffers and copies memory. `memoryview` creates a lightweight descriptor pointing directly to existing C memory buffers without allocation ($O(1)$ zero-copy slicing).

### Verified Solution
```python
def process_packet_header(raw_bytes: bytes) -> tuple[memoryview, memoryview]:
    """
    Zero-copy binary buffer slice using memoryview protocol.
    Avoids heap memory allocation during packet slicing.
    """
    mv = memoryview(raw_bytes)
    header = mv[:64]        # Zero-copy slice (O(1) pointer view)
    payload = mv[64:1024]   # Zero-copy slice
    return header, payload

# Verification Tests
packet = b"X" * 2048
hdr, body = process_packet_header(packet)
assert len(hdr) == 64
assert len(body) == 960
assert hdr.obj is packet  # Points directly to original C memory buffer!
```

---

## Question 2: Lock-Free Single-Producer Single-Consumer Queue Simulator (CPython Atomics)
**Difficulty**: Hard  
**Round**: Systems Architecture & Quant Dev  

### Question
Implement a fixed-capacity Single-Producer Single-Consumer (SPSC) queue using `collections.deque` with bounded size and non-blocking `push()` / `pop()` methods.

### Detailed Technical Explanation
In low-latency architectures, blocking mutex locks introduce non-deterministic OS thread scheduling latencies. SPSC queues rely on lock-free non-blocking operations (`push()` returns `False` if full rather than blocking).

### Verified Solution
```python
from collections import deque
from typing import Optional, Any

class FixedSPSCQueue:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = deque()

    def push(self, item: Any) -> bool:
        """Non-blocking push. Returns False if full."""
        if len(self.buffer) >= self.capacity:
            return False
        self.buffer.append(item)
        return True

    def pop(self) -> Optional[Any]:
        """Non-blocking pop. Returns None if empty."""
        if not self.buffer:
            return None
        return self.buffer.popleft()

# Verification Tests
q = FixedSPSCQueue(capacity=2)
assert q.push(10) is True
assert q.push(20) is True
assert q.push(30) is False  # Queue full!
assert q.pop() == 10
assert q.push(30) is True  # Space opened up
```
