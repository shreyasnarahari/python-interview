"""Reference for memory-and-gc/build.

The buffer belongs to the receiver, and a payload is only lent. "with" ends the loan at the moment
when the generator goes on or is closed, so nobody has to rely on reference counts for it. A for
loop that ends early closes the generator only when its last reference goes, which is immediately
in CPython. If that is not good enough, use contextlib.closing().

The position moves before the message is given out. So a message whose handler fails is not given
out again; the caller has seen it, and must decide what to do about it.

feed() removes old messages before it adds anything. Both steps change the size of the buffer, so
both raise BufferError while there is a view. Doing this in one place, and not after each message,
also means that the remaining bytes move once per feed() instead of once per message.

Alternative: give out bytes(payload). For small messages that is simpler and hardly slower, and
nobody can break it by keeping a view. Views pay off for large payloads that go on to a file, a
socket or a parser.
"""

import struct
from collections.abc import Iterator

_HEADER = struct.Struct(">BI")


class Receiver:
    def __init__(self, limit: int = 1 << 24) -> None:
        self._limit = limit
        self._buffer = bytearray()
        self._position = 0  # where the next message begins

    def feed(self, data: bytes) -> None:
        del self._buffer[: self._position]
        self._position = 0
        self._buffer += data

    def messages(self) -> Iterator[tuple[int, memoryview]]:
        while len(self._buffer) - self._position >= _HEADER.size:
            kind, length = _HEADER.unpack_from(self._buffer, self._position)
            if length > self._limit:
                raise ValueError(f"a message of {length} bytes is above the limit {self._limit}")
            start = self._position + _HEADER.size
            end = start + length
            if end > len(self._buffer):
                return
            self._position = end
            with (
                memoryview(self._buffer) as whole,
                whole[start:end] as part,
                part.toreadonly() as payload,
            ):
                yield kind, payload
