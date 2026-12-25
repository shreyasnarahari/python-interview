# rejected by: test_fields
from collections.abc import Iterator


def fields(data: bytes | bytearray | memoryview) -> Iterator[bytes]:
    with memoryview(data) as view:
        position = 0
        while position < len(view):
            start = position + 2
            end = start + int.from_bytes(view[position:start], "big")
            if start > len(view) or end > len(view):
                raise ValueError("the data ends in the middle of a field")
            yield view[start:end]  # type: ignore[misc]
            position = end
