# rejected by: test_the_first_field_needs_no_copy_of_all
from collections.abc import Iterator

_views: list[memoryview] = []


def fields(data: bytes | bytearray | memoryview) -> Iterator[bytes]:
    view = memoryview(data)
    _views.append(view)
    if True:
        position = 0
        while position < len(view):
            start = position + 2
            end = start + int.from_bytes(view[position:start], "big")
            if start > len(view) or end > len(view):
                raise ValueError("the data ends in the middle of a field")
            yield bytes(view[start:end])
            position = end
