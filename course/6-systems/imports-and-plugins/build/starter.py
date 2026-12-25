"""Load plugins from one file, through the import system instead of around it."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path


@contextmanager
def bundle(path: Path) -> Iterator[None]:
    """Make the modules in a bundle importable inside a "with" block.

    A bundle is a JSON file with an object that maps full module names to source text:

        {"addons": "", "addons.tax": "from .rates import RATE\\n", "addons.rates": "RATE = 19\\n"}

    - Inside the block, "import addons.tax", "from addons import tax" and the relative import above
      work as with ordinary files. A module that other names are below is a package.
    - Names that are not in the bundle are none of its business. If a module can also be found in
      the ordinary way, that one wins: a bundle must not be able to replace json.
    - __spec__ is complete: name, loader, parent, and origin. origin and __file__ are the path of
      the bundle, a slash, and the name of the file that the module would be in, such as
      "<path>/addons/tax.py" or "<path>/addons/__init__.py". importlib.util.find_spec() works, and
      does not run the module.
    - If a plugin raises an error, its traceback shows this file name, the line number, and the
      line of source text.
    - A module runs once, however often it is imported. If it fails, it is not in sys.modules, and
      the error is that of the module itself.
    - Do not change sys.path, and write nothing to the disk.
    - After the block, also if it raised an error, sys.meta_path is as before, and the modules of
      the bundle are gone from sys.modules. So the next bundle can use the same names.
    """
    raise NotImplementedError


@dataclass(frozen=True)
class Report:
    plugins: dict[str, Callable[..., object]]
    failures: dict[str, str]


def load_plugins(path: Path, package: str) -> Report:
    """Import all modules directly below a package of a bundle, and collect their plugins.

    A plugin is a callable with the name "plugin" in its module. Both dictionaries have the full
    module names as keys, in alphabetical order.

    One broken plugin must not stop the others, and nobody should have to guess what is wrong with
    it. failures contains the complete traceback as text, also if a module that the plugin needs is
    missing. A module without a plugin is a failure as well; its text says what is missing.
    KeyboardInterrupt and the like are not failures of a plugin, and go through to the caller.
    """
    raise NotImplementedError
