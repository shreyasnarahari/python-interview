# rejected by: test_names_that_begin_alike
import importlib
from collections.abc import Callable


def slow_encode(text: str) -> bytes:
    return text.encode()


def load_codec(name: str) -> tuple[Callable[[str], bytes], str]:
    try:
        module = importlib.import_module(name)
    except ModuleNotFoundError as error:
        if error.name is not None and name.startswith(error.name):
            return slow_encode, "slow"
        raise
    encode: Callable[[str], bytes] = module.encode
    return encode, "fast"
