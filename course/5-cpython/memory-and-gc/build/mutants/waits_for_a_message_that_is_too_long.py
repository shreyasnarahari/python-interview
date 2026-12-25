# rejected by: test_a_length_above_the_limit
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
            start = self._position + _HEADER.size
            end = start + length
            if end > len(self._buffer):
                return
            if length > self._limit:
                raise ValueError(f"a message of {length} bytes is above the limit {self._limit}")
            self._position = end
            with (
                memoryview(self._buffer) as whole,
                whole[start:end] as part,
                part.toreadonly() as payload,
            ):
                yield kind, payload
