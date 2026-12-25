"""Time: 20 minutes.

Symptom: since the last update of the library "fastcodec", all our servers use the slow way again.
Nobody has noticed for weeks: there was no error and no line in the log. On one server, the library
is installed and broken; on another one, it needs a library of its own that is missing.

load_codec(name) should:

- return (encode, "fast") if the module with this name can be imported, with its function encode;
- return (slow_encode, "slow") if there is no such module. That is a normal case, and says nothing;
- let every other problem through as it is: an error inside of the module, also an ImportError about
  *another* module, and an AttributeError if it has no encode;
- work for a module in a package, such as "codecs_pack.fast". If the package is missing, so is the
  module.
"""

import importlib
from collections.abc import Callable


def slow_encode(text: str) -> bytes:
    return text.encode()


def load_codec(name: str) -> tuple[Callable[[str], bytes], str]:
    try:
        module = importlib.import_module(name)
        return module.encode, "fast"
    except Exception:
        return slow_encode, "slow"
