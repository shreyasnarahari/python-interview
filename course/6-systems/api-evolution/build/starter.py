"""Two decorators for a library that changes its interface without surprising anybody."""

from collections.abc import Callable


def deprecated[**P, T](
    advice: str, *, since: str, removal: str
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Mark a function or method that will go away.

        @deprecated("use load() with a path", since="1.4", removal="2.0")
        def load_file(name: str) -> bytes: ...

    - Each call gives exactly one DeprecationWarning, before the function runs. If somebody has
      turned warnings into errors, the function does not run at all. Decorating, importing and
      looking at the function give no warning.
    - The warning points to the line that calls the function, not into this module.
    - Its text contains the name of the function, the advice, and both versions.
    - Apart from that, nothing changes: result, errors, name, docstring and signature. It works for
      methods, also below @staticmethod and @classmethod, and for async functions, which remain
      async functions for inspect.iscoroutinefunction().
    - The attribute __deprecated__ of the result is the text of the warning, on every version.
      Editors and type checkers look for it. From 3.13 on, warnings.deprecated does most of this
      work, and should be used. On 3.12 it does not exist.
    """
    raise NotImplementedError


def renamed_parameter[**P, T](
    old: str, new: str, *, since: str, removal: str
) -> Callable[[Callable[P, T]], Callable[..., T]]:
    """Accept the old name of a keyword argument for a while.

        @renamed_parameter("colour", "color", since="1.4", removal="2.0")
        def draw(shape: str, color: str = "black") -> str: ...

    - draw("box", colour="red") does the same as draw("box", color="red"), with one
      DeprecationWarning at the line of the caller. Its text contains both names and both versions.
    - Calls with the new name, with a position, or without this argument give no warning.
    - Whoever passes both names, or the old name and also the position of the new one, gets a
      TypeError, as for any argument that is given twice.
    - The signature of the function shows only the new name. Name and docstring stay. It works for
      methods and async functions as well.
    - If the function has no parameter with the new name, that is a mistake of the library. Raise
      TypeError while decorating.
    """
    raise NotImplementedError
