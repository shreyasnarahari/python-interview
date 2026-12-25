"""Reference for an-optional-library.

"except Exception" cannot tell "not installed" from "broken". ModuleNotFoundError has the attribute
name: the module that could not be found. If that is the one we have asked for, or a package that it
is in, the library is not there. If it is another one, the library is there and incomplete.

Asking importlib.util.find_spec() first is an alternative. For "a.b" it imports "a", so it raises
the same error if the package is missing, and somebody has to look at the name all the same.
"""

import importlib
from collections.abc import Callable


def slow_encode(text: str) -> bytes:
    return text.encode()


def load_codec(name: str) -> tuple[Callable[[str], bytes], str]:
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name is not None and f"{name}.".startswith(f"{error.name}."):
            return slow_encode, "slow"
        raise
    encode: Callable[[str], bytes] = module.encode
    return encode, "fast"
