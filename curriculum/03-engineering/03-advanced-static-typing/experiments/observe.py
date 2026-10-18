import inspect
from collections.abc import Callable
from functools import wraps


def preserved[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return function(*args, **kwargs)
    return wrapper


@preserved
def greet(name: str, *, punctuation: str = "!") -> str:
    return f"Hello {name}{punctuation}"


def main() -> None:
    assert greet("Python", punctuation=".") == "Hello Python."
    assert str(inspect.signature(greet)) == "(name: str, *, punctuation: str = '!') -> str"
