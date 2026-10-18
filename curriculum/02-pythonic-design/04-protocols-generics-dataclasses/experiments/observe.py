from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int


def first[T](values: list[T]) -> T:
    return values[0]


def main() -> None:
    point = first([Point(1, 2)])
    assert point == Point(1, 2)
    assert not hasattr(point, "__dict__")
