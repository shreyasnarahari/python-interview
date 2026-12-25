# rejected by: test_a_broken_library_is_no_missing_one
import importlib
from collections.abc import Callable


def slow_encode(text: str) -> bytes:
    return text.encode()


def load_codec(name: str) -> tuple[Callable[[str], bytes], str]:
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        del error
        return slow_encode, "slow"
    encode: Callable[[str], bytes] = module.encode
    return encode, "fast"
