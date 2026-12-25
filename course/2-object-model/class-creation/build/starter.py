"""A small version of @dataclass that reads annotations correctly on every Python version."""


def record[T](cls: type[T]) -> type[T]:
    """Turn annotated names into fields, and add the methods that a plain record needs.

    @record
    class Point:
        x: int
        y: int = 0
        unit: ClassVar[str] = "cm"     # not a field

    Point(1), Point(1, 2), Point(x=1, y=2)

    Which names are fields:
    - Names that are annotated in the class itself, in their order. A value of the same name in
      the class is the default.
    - Before them, the fields of base classes that are records. A field that is annotated again
      keeps its place and takes the new default, or none if there is none.
    - Not: annotations of a base class that is not a record, and annotations with ClassVar. That
      also holds for typing.ClassVar[int] and when the annotation is a string.

    What record() adds:
    - __init__ takes the fields by position or by name. Missing, unknown and extra arguments
      raise TypeError. inspect.signature(Point) shows the fields and their defaults.
    - __repr__ gives Point(x=1, y=2).
    - __eq__ compares the fields of two objects of the same class, and leaves everything else to
      the other side. Records can change, so they have no hash.
    - __match_args__ lists the fields.
    - A method that the class defines itself stays as it is.
    - The result is the same class, not a new one.

    What it refuses, with a TypeError that names the field:
    - a field without a default after one with a default;
    - a default that is a list, dict or set, because all objects would share it.

    record() never evaluates an annotation. A name that is defined later or imported only for
    type checkers must not raise, and code inside a string must not run. That holds from Python
    3.12 on, where annotations are stored in two different ways.
    """
    raise NotImplementedError
