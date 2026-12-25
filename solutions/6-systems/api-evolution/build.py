"""Reference for api-evolution/build.

The warning belongs to the caller, because only the caller can do something about it. That is also
what makes it visible: by default, Python shows a DeprecationWarning only if it points into the
program that was started, and pytest shows all of them with file and line.

On 3.13 and later, warnings.deprecated does the work and sets __deprecated__. The branch for 3.12
does the same by hand. For an async function, the wrapper must be an async function for inspect,
but it must warn when it is called, not when the coroutine is awaited: at that moment, the caller
may be the event loop. So it is a plain function that is marked as a coroutine function.

renamed_parameter() lets Python itself find an argument that is given twice. It passes the value on
under the new name, and the call fails as it always does.
"""

import functools
import inspect
import sys
import warnings
from collections.abc import Callable


def _keep_async[**P, T](function: Callable[P, T], wrapper: Callable[P, T]) -> Callable[P, T]:
    if inspect.iscoroutinefunction(function):
        inspect.markcoroutinefunction(wrapper)
    return wrapper


def _warn_before[**P, T](function: Callable[P, T], text: str) -> Callable[P, T]:
    """What warnings.deprecated does, for Python 3.12."""

    @functools.wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        warnings.warn(text, DeprecationWarning, stacklevel=2)
        return function(*args, **kwargs)

    vars(wrapper)["__deprecated__"] = text
    return _keep_async(function, wrapper)


def deprecated[**P, T](
    advice: str, *, since: str, removal: str
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    def decorate(function: Callable[P, T]) -> Callable[P, T]:
        name = getattr(function, "__qualname__", repr(function))
        text = f"{name}() is deprecated since {since} and goes away in {removal}: {advice}"
        if sys.version_info >= (3, 13):
            return warnings.deprecated(text)(function)
        else:
            return _warn_before(function, text)

    return decorate


def renamed_parameter[**P, T](
    old: str, new: str, *, since: str, removal: str
) -> Callable[[Callable[P, T]], Callable[..., T]]:
    def decorate(function: Callable[P, T]) -> Callable[..., T]:
        name = getattr(function, "__qualname__", repr(function))
        if new not in inspect.signature(function).parameters:
            raise TypeError(f"{name}() has no parameter {new!r}")
        text = (
            f"the argument {old!r} of {name}() is called {new!r} since {since}, "
            f"and the old name goes away in {removal}"
        )

        @functools.wraps(function)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            if old in kwargs:
                if new in kwargs:
                    raise TypeError(f"{name}() got both {old!r} and {new!r}, which are the same")
                warnings.warn(text, DeprecationWarning, stacklevel=2)
                kwargs[new] = kwargs.pop(old)
            return function(*args, **kwargs)

        return _keep_async(function, wrapper)

    return decorate
