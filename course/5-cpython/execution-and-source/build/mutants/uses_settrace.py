# rejected by: test_only_the_given_functions_pay
# rejected by: test_all_threads_count
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from types import CodeType, FrameType
from typing import Any


def _with_inner_code(code: CodeType) -> Iterator[CodeType]:
    yield code
    for constant in code.co_consts:
        if isinstance(constant, CodeType):
            yield from _with_inner_code(constant)


class Tracer:
    def __init__(self, *functions: Callable[..., object], once: bool = False) -> None:
        self.calls: Counter[str] = Counter()
        self.lines: Counter[tuple[str, int]] = Counter()
        self._once = once
        self._codes = {code for item in functions for code in _with_inner_code(item.__code__)}

    def __enter__(self) -> "Tracer":
        sys.settrace(self._trace)
        return self

    def __exit__(self, *_: object) -> None:
        sys.settrace(None)

    def _trace(self, frame: FrameType, event: str, _: Any) -> Any:
        code = frame.f_code
        if code not in self._codes:
            return None
        if event == "call" and frame.f_lasti <= 2:
            self.calls[code.co_qualname] = 1 if self._once else self.calls[code.co_qualname] + 1
        elif event == "line":
            key = (code.co_qualname, frame.f_lineno)
            self.lines[key] = 1 if self._once else self.lines[key] + 1
        return self._trace
