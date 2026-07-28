# Topic 04 — Real Interview Questions & Answers

### Company Tags: Amazon, Meta, Microsoft

#### Q1 [Amazon]: Implement a custom `Vector2D` class that supports addition (`+`), scalar multiplication (`*`), equality (`==`), and hashability (`hash()`).
```python
class Vector2D:
    __slots__ = ('_x', '_y')

    def __init__(self, x: float, y: float):
        self._x = float(x)
        self._y = float(y)

    @property
    def x(self) -> float:
        return self._x

    @property
    def y(self) -> float:
        return self._y

    def __add__(self, other):
        if not isinstance(other, Vector2D):
            return NotImplemented
        return Vector2D(self._x + other._x, self._y + other._y)

    def __mul__(self, scalar: float):
        return Vector2D(self._x * scalar, self._y * scalar)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Vector2D):
            return False
        return self._x == other._x and self._y == other._y

    def __hash__(self) -> int:
        return hash((self._x, self._y))

    def __repr__(self) -> str:
        return f"Vector2D({self._x}, {self._y})"

# Verification
v1 = Vector2D(1, 2)
v2 = Vector2D(3, 4)
assert v1 + v2 == Vector2D(4, 6)
assert v1 * 2 == Vector2D(2, 4)
assert hash(v1) == hash(Vector2D(1, 2))
```
