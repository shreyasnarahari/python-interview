"""Gate: clean up everything, and lose no error. See brief.md."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from types import TracebackType
from typing import Self


class Scope:
    def __enter__(self) -> Self:
        raise NotImplementedError

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        raise NotImplementedError

    def enter[T](self, manager: AbstractContextManager[T, bool | None]) -> T:
        raise NotImplementedError

    def defer[**P](self, function: Callable[P, object], *args: P.args, **kwargs: P.kwargs) -> None:
        raise NotImplementedError
