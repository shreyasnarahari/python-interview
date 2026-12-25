# rejected by: test_a_broken_library_is_no_missing_one
import importlib
from collections.abc import Callable


def slow_encode(text: str) -> bytes:
    return text.encode()


def load_codec(name: str) -> tuple[Callable[[str], bytes], str]:
    try:
        module = importlib.import_module(name)
    except ImportError as error:
        if not isinstance(error, ModuleNotFoundError):
            return slow_encode, "slow"
        if error.name is not None and f"{name}.".startswith(f"{error.name}."):
            return slow_encode, "slow"
        raise
    encode: Callable[[str], bytes] = module.encode
    return encode, "fast"
