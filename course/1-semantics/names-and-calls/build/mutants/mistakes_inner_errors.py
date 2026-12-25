# rejected by: test_call_with_passes_errors_on
import inspect
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from typing import Any


class _Remove:
    def __repr__(self) -> str:
        return "REMOVE"


REMOVE = _Remove()


def _copy(value: Any) -> Any:
    if isinstance(value, dict):
        return merge(value, {})
    if isinstance(value, list):
        return [_copy(item) for item in value]
    return value


def merge(base: Mapping[str, Any], changes: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in {**base, **changes}.items():
        old = base.get(key)
        if isinstance(value, dict):
            both = key in changes and isinstance(old, dict)
            result[key] = merge(old if both else {}, value)  # type: ignore[arg-type]
        elif value is not REMOVE:
            result[key] = _copy(value)
    return result


def make_history[T](
    limit: int, start: Iterable[T] = ()
) -> tuple[Callable[[T], None], Callable[[], T], Callable[[], list[T]]]:
    items = deque(start, maxlen=limit)

    def entries() -> list[T]:
        return list(items)

    return items.append, items.pop, entries


def call_with[R](function: Callable[..., R], values: Mapping[str, Any]) -> R:
    positional: list[Any] = []
    named: dict[str, Any] = {}
    missing: list[str] = []
    rest = dict(values)
    takes_rest = False
    for name, parameter in inspect.signature(function).parameters.items():
        if parameter.kind is parameter.VAR_KEYWORD:
            takes_rest = True
            continue
        if parameter.kind is parameter.VAR_POSITIONAL:
            continue
        only_by_position = parameter.kind is parameter.POSITIONAL_ONLY
        # With **options, a function can have a positional-only "x" and an option "x". The
        # parameter comes first.
        if name in rest:
            value = rest.pop(name)
        elif parameter.default is parameter.empty:
            missing.append(name)
            continue
        elif only_by_position:
            value = parameter.default
        else:
            continue
        if only_by_position:
            positional.append(value)
        else:
            named[name] = value
    if missing:
        raise TypeError(f"missing values for {', '.join(missing)}")
    try:
        return function(*positional, **named, **(rest if takes_rest else {}))
    except TypeError as error:
        raise TypeError("missing values") from error
