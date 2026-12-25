"""Gate: track changes in the mapper. See brief.md.

Copy Condition, Field and Model from your build exercise and extend them.
"""

from typing import Any


class _Unset:
    def __repr__(self) -> str:
        return "UNSET"


UNSET = _Unset()


class Field:
    def __init__(self, kind: type, *, check: Any = None) -> None:
        raise NotImplementedError


class Model:
    def __init__(self, **values: Any) -> None:
        raise NotImplementedError

    @classmethod
    def fields(cls) -> list[str]:
        raise NotImplementedError

    def changes(self) -> dict[str, tuple[object, object]]:
        raise NotImplementedError

    def commit(self) -> None:
        raise NotImplementedError

    def rollback(self) -> None:
        raise NotImplementedError
