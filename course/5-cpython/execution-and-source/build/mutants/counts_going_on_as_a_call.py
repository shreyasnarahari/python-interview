# rejected by: test_a_generator_begins_once
import sys
import threading
from collections import Counter
from collections.abc import Callable, Iterator
from types import CodeType, TracebackType

_TOOL_IDS = range(6)  # sys.monitoring has six IDs for tools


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
        self._lock = threading.Lock()
        self._tool: int | None = None

    def __enter__(self) -> "Tracer":
        monitoring, events = sys.monitoring, sys.monitoring.events
        free = [tool for tool in _TOOL_IDS if monitoring.get_tool(tool) is None]
        if not free:
            raise RuntimeError("every tool ID of sys.monitoring is in use")
        self._tool = tool = free[-1]
        monitoring.use_tool_id(tool, "Tracer")
        monitoring.register_callback(tool, events.PY_START, self._on_start)
        monitoring.register_callback(tool, events.PY_RESUME, self._on_start)
        monitoring.register_callback(tool, events.LINE, self._on_line)
        for code in self._codes:
            monitoring.set_local_events(
                tool, code, events.PY_START | events.PY_RESUME | events.LINE
            )
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        monitoring, events = sys.monitoring, sys.monitoring.events
        tool, self._tool = self._tool, None
        assert tool is not None
        for code in self._codes:
            monitoring.set_local_events(tool, code, events.NO_EVENTS)
        monitoring.register_callback(tool, events.PY_START, None)
        monitoring.register_callback(tool, events.LINE, None)
        monitoring.free_tool_id(tool)

    def _on_start(self, code: CodeType, offset: int) -> object:
        return self._count(self.calls, code.co_qualname)

    def _on_line(self, code: CodeType, line: int) -> object:
        return self._count(self.lines, (code.co_qualname, line))

    def _count[T](self, counter: Counter[T], key: T) -> object:
        with self._lock:
            # One line can consist of several places, each of which reports itself once.
            counter[key] = 1 if self._once else counter[key] + 1
        return sys.monitoring.DISABLE if self._once else None
