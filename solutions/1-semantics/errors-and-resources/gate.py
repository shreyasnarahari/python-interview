"""Reference for errors-and-resources/gate.

Every cleanup becomes a function that takes the current error and says whether it has dealt with
it. The rest is one loop.

__exit__ must not raise the error that it was given. Returning False lets the "with" statement go
on with it, which keeps its traceback clean. "from None" hides the context of a group, because the
context is the error from the block, and that is already in the group.

ExitStack raises only the last error, and links the others through __context__. That is what
nested "with" statements do, so it is right for code that must behave like them. Callers who want
to handle a certain type of error find it more easily in a group, with except*.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from types import TracebackType
from typing import Self


def _combine(errors: list[BaseException]) -> BaseException | None:
    if len(errors) <= 1:
        return errors[0] if errors else None
    return BaseExceptionGroup("several errors", errors)


class Scope:
    def __init__(self) -> None:
        self._cleanups: list[Callable[[BaseException | None], bool]] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        pending = [] if error is None else [error]
        while self._cleanups:
            cleanup = self._cleanups.pop()
            current = _combine(pending)
            try:
                if cleanup(current):
                    pending.clear()
            except BaseException as new:
                if new is not current:
                    pending.append(new)
        result = _combine(pending)
        if result is None:
            return True
        if result is error:
            return False
        raise result from None

    def enter[T](self, manager: AbstractContextManager[T, bool | None]) -> T:
        value = manager.__enter__()

        def leave(error: BaseException | None) -> bool:
            if error is None:
                return bool(manager.__exit__(None, None, None))
            return bool(manager.__exit__(type(error), error, error.__traceback__))

        self._cleanups.append(leave)
        return value

    def defer[**P](self, function: Callable[P, object], *args: P.args, **kwargs: P.kwargs) -> None:
        def call(_: BaseException | None) -> bool:
            function(*args, **kwargs)
            return False

        self._cleanups.append(call)
