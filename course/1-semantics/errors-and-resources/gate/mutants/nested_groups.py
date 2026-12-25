# rejected by: test_several_errors_make_a_group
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
                    pending[:] = [BaseExceptionGroup("nested", [*pending, new])]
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
