# Import system and plugins

**Category: Python import system and application architecture.** `importlib.import_module` imports absolute or relative names programmatically. Importing executes top-level module code, so plugin discovery is not a safe way to inspect untrusted code.

```python verified
import importlib

names = ("math", "json", "math")
modules = [importlib.import_module(name) for name in sorted(set(names))]
assert [module.__name__ for module in modules] == ["json", "math"]
```

An explicit module-name list has the smallest discovery surface. `pkgutil.walk_packages` can enumerate children of an already importable package when convention-based discovery is useful. Neither approach requires modifying `sys.path`; installation and the application environment own importability.

The solution contract is a module-level `plugin` object with a non-empty string `name` and a callable `transform(text)`. A `Protocol` describes that shape statically. Runtime validation still needs explicit checks: protocol checks and `callable` do not prove that a callable accepts one string or returns one.

```python illustrative
from typing import Protocol

class Plugin(Protocol):
    @property
    def name(self) -> str: ...
    def transform(self, text: str) -> str: ...
```

Discovery returns a report rather than updating a process-global registry. The report retains successfully loaded plugins and a failure for each module that could not be imported or validated. Failure text includes the exception type and message, while the structured module field supports reliable diagnostics. Sorting resolved module names makes results deterministic; explicit names are also deduplicated.

Catch `Exception` around individual plugin imports so one ordinary failure does not abort the batch. Do not catch `BaseException`: process-control exceptions such as `KeyboardInterrupt` should not become plugin validation errors. Plugin execution is a separate trust and failure boundary from plugin loading.
