# Imports and plugins

After this unit you can explain what `import x` does, find out why a module is missing, there twice or the wrong one, and extend the import system in the rare case in which nothing simpler works.

You need [errors-and-resources](../../1-semantics/errors-and-resources/) and [packaging](../../3-engineering/packaging/). The import system is part of the language and of `importlib`; exceptions are marked. An ID in brackets marks a statement that CI tests on every version.

## The model

`import shop.tax` does four things, for `shop` first and then for `shop.tax`:

1. **Look into `sys.modules`.** This dictionary has every module that was loaded, by its full name. If the name is there, the import is over.
2. **Find.** Python asks each *finder* in the list `sys.meta_path` whether it knows the module. The first one that does returns a *spec*: the name, where the source is, and which *loader* can load it. The last finder in the list is the one that searches the folders in `sys.path`.
3. **Load.** Python creates an empty module, puts it into `sys.modules`, and only then lets the loader run the code of the module from top to bottom. If that fails, the entry is removed again.
4. **Bind the name.** `import shop.tax` binds `shop`. `from shop.tax import RATE` looks up `RATE` in the module now, and binds the *object* that it finds.

So a module is code that runs once, and an entry in a dictionary.

```python verified
import importlib.util
import sys

spec = importlib.util.find_spec("colorsys")
assert spec is not None and spec.origin is not None
assert spec.origin.endswith("colorsys.py")
assert "colorsys" not in sys.modules  # found, but not loaded

import colorsys

assert sys.modules["colorsys"] is colorsys
assert colorsys.__spec__.name == "colorsys"
assert not hasattr(sys.modules["colorsys"], "nothing")
```

`find_spec` answers most questions about a missing or wrong module: it says which file would be used, without running it. For `a.b` it has to import `a`, because `a.__path__` says where to look for `b`.

## Where the model stops

**A name is not a file.** `sys.modules` knows names. If one file is reachable under two names, it runs twice, and there are two copies of everything in it: two classes that are not equal, two registries, two locks. The usual way to get there is `python -m shop.app`. This runs the file under the name `__main__`. If another module then imports `shop.app`, that is a new name.

**The first match wins.** `sys.path` begins with the folder of the script, or with the current folder if you use `-m`. A file `random.py` in it hides the module of the standard library, not only for you, but for every library that imports `random`. From 3.13 on, the error message tells you about it [claim:cpython.import.shadow-hint].

**A module can be seen half-finished.** It is in `sys.modules` before its code has run. That is what makes circular imports possible at all, and what makes them fail in strange ways.

**A plugin is code.** Importing it runs it, with all your rights. No finder and no check of a plugin's attributes makes it safe to load a file that you do not trust.

## Worked examples

### Fails: two modules that need each other

```python verified
import importlib
import sys
import tempfile
from pathlib import Path

folder = Path(tempfile.mkdtemp())
(folder / "engine.py").write_text("from wheel import SIZE\nPOWER = SIZE * 2\n")
(folder / "wheel.py").write_text("import engine\nSIZE = 4\nSPEED = engine.POWER\n")
sys.path.insert(0, str(folder))

importlib.invalidate_caches()
try:
    importlib.import_module("wheel")
except ImportError as error:
    message = str(error)
assert "cannot import name 'SIZE'" in message
assert "wheel" not in sys.modules and "engine" not in sys.modules
```

Follow the steps. `wheel` enters `sys.modules` and begins to run. Its first line loads `engine`. That one asks for `wheel`, finds it in `sys.modules`, and wants `SIZE` from it. But `wheel` has not got further than its first line.

Moving an import to the end of a file or into a function can make the error go away. But whether it works then depends on who comes first. Three repairs remove the circle:

- Move what both need into a third module, below both.
- Move what needs both into a third module, above both.
- If a name is only needed for an annotation, import it under `if TYPE_CHECKING:`.

If you cannot avoid a circle, `import engine` survives more than `from engine import POWER`, because it looks up the name later, when it is used.

### Plugins without any magic

You want other packages to add commands to yours. They declare it in their `pyproject.toml`, and you ask the standard library which ones are installed:

```toml
[project.entry-points."shop.commands"]
refund = "shop_refund.command:run"
```

```python verified
from importlib.metadata import EntryPoint, entry_points

assert list(entry_points(group="shop.commands")) == []  # nobody has installed one here

point = EntryPoint(name="sqrt", value="math:sqrt", group="shop.commands")
assert point.load()(9) == 3.0
```

`entry_points` reads metadata and imports nothing. `load()` imports the module and gets the attribute. So you can list all plugins cheaply, and load only the one that is needed. Three rules make such a system bearable: sort the names, so that the order does not depend on the installation; report each failure with the name of the plugin and its traceback, and go on; and let `KeyboardInterrupt` through, because it is not the fault of a plugin.

### A finder of your own

If the source is not in files at all, you need a finder. This one makes modules out of a dictionary:

```python verified
import importlib.abc
import importlib.util
import sys
from types import ModuleType

SETTINGS = {"settings_test": {"debug": True}, "settings_live": {"debug": False}}


class SettingsImporter(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name: str, path: object, target: object = None) -> object:
        if name not in SETTINGS:
            return None  # let the others try
        return importlib.util.spec_from_loader(name, self, origin="SETTINGS")

    def exec_module(self, module: ModuleType) -> None:
        vars(module).update(SETTINGS[module.__name__])


importer = SettingsImporter()
sys.meta_path.append(importer)
try:
    import settings_test

    assert settings_test.debug is True
    assert settings_test.__spec__.origin == "SETTINGS"
finally:
    sys.meta_path.remove(importer)
```

A finder answers for its own names and returns `None` for all others. A loader fills the module and leaves `sys.modules` alone, because the import system adds and removes the entry itself. `importlib.abc` has classes for the common cases: if you have source text, `InspectLoader` and `ExecutionLoader` compile it for you. They ask you for the text, for the file name, and whether the module is a package. If you answer these questions, tracebacks show the right lines, too.

### What makes a start slow

`python -X importtime -m shop.app` writes a line for each module, with its own time and the time including everything below it. Two things to know before you read it. The first run after an installation is slower, because it compiles the source, so run it twice. And modules that are loaded with `importlib.import_module` have no line of their own; you only see what they import [claim:cpython.importtime.import-module].

If something large is needed only sometimes, import it where it is used. There are three ways:

- an `import` inside the function that needs it, which works everywhere;
- from 3.15 on, `lazy import sqlite3` at the top of the file [claim:language.lazy-import]: the name is there, and the module is loaded when it is used for the first time;
- `importlib.util.LazyLoader`, which does something similar on older versions, for whole modules only.

All three move the error as well. A missing library is noticed when somebody needs it, perhaps weeks later. So add a check that imports everything, and run it in your tests.

## Edge cases

- **`except ImportError: pass`** around an optional import also hides an error *inside* the module that you wanted. Check `error.name`, or let it fail.
- **`import_module("a.b")`** returns `a.b`, but `__import__("a.b")` returns `a`. Use the first one.
- **Relative imports** need to know their package. They fail in a file that is run as a script, because `__main__` has none.
- **`__file__` is optional.** Built-in modules do not have one. To read data files, use `importlib.resources`, which works for every loader that supports it.
- **`from config import DEBUG`** copies the binding. If somebody changes `config.DEBUG` later, you do not see it.
- **`importlib.reload`** runs the code again in the same module. Objects of the old classes stay, and are no instances of the new ones.

## When not to use it

- **A finder** for plugins in a folder or a zip file: put the folder or the file on `sys.path` when the program starts, or better, install the plugins. The standard library can already import from zip files.
- **Changing `sys.path` in a module.** It affects the whole process and depends on who is imported first. Install your package instead, even while you develop it (`uv pip install -e .`).
- **Lazy imports in a server.** It starts once. Load everything at the start, and fail there, not at the first request.
- **A plugin system for one known extension.** Call a function. You can still open the door when a second person knocks.

## Sources

- [The import system](https://docs.python.org/3/reference/import.html), in particular "Finders and loaders" and "Loading"
- [importlib](https://docs.python.org/3/library/importlib.html), with recipes at the end, and [importlib.metadata](https://docs.python.org/3/library/importlib.metadata.html)
- [PEP 451: A ModuleSpec type](https://peps.python.org/pep-0451/), [PEP 810: Explicit lazy imports](https://peps.python.org/pep-0810/)
- [Entry points specification](https://packaging.python.org/en/latest/specifications/entry-points/)
