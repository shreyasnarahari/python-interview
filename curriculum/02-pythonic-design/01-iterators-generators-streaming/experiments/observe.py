from collections.abc import Iterator


def numbers() -> Iterator[int]:
    yield from range(5)


def main() -> None:
    stream = numbers()
    assert next(stream) == 0
    assert list(stream) == [1, 2, 3, 4]
    assert list(stream) == []
