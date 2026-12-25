# rejected by: test_a_module_that_fails
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import sys
import traceback
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, cast

broken: dict[str, Exception] = {}


class _BundleImporter(importlib.abc.MetaPathFinder, importlib.abc.ExecutionLoader):
    def __init__(self, path: Path) -> None:
        self._path = path
        self.sources: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))

    def find_spec(
        self, fullname: str, path: Sequence[str] | None, target: ModuleType | None = None
    ) -> importlib.machinery.ModuleSpec | None:
        if fullname not in self.sources:
            return None
        return importlib.util.spec_from_file_location(
            fullname,
            self.get_filename(fullname),
            loader=cast(Any, self),  # typeshed wants load_module(), which 3.15 does not have
            submodule_search_locations=[] if self.is_package(fullname) else None,
        )

    def is_package(self, fullname: str) -> bool:
        return any(name.startswith(f"{fullname}.") for name in self.sources)

    def get_filename(self, fullname: str) -> str:
        file = "/__init__.py" if self.is_package(fullname) else ".py"
        return f"{self._path}/{fullname.replace('.', '/')}{file}"

    def load_module(self, fullname: str) -> ModuleType:
        return sys.modules[fullname]

    def exec_module(self, module: ModuleType) -> None:
        name = module.__name__
        code = compile(self.get_source(name), self.get_filename(name), "exec")
        try:
            exec(code, module.__dict__)
        except Exception as error:
            broken[name] = error

    def get_source(self, fullname: str) -> str:
        return self.sources[fullname]


@contextmanager
def _installed(path: Path) -> Iterator[_BundleImporter]:
    importer = _BundleImporter(path)
    sys.meta_path.append(importer)
    try:
        yield importer
    finally:
        sys.meta_path.remove(importer)
        for name, module in list(sys.modules.items()):
            if getattr(getattr(module, "__spec__", None), "loader", None) is importer:
                del sys.modules[name]


@contextmanager
def bundle(path: Path) -> Iterator[None]:
    with _installed(path):
        yield


@dataclass(frozen=True)
class Report:
    plugins: dict[str, Callable[..., object]]
    failures: dict[str, str]


def load_plugins(path: Path, package: str) -> Report:
    plugins: dict[str, Callable[..., object]] = {}
    failures: dict[str, str] = {}
    with _installed(path) as importer:
        for name in sorted(importer.sources):
            if name.rpartition(".")[0] != package:
                continue
            try:
                plugin = getattr(importlib.import_module(name), "plugin", None)
            except Exception:
                failures[name] = traceback.format_exc()
                continue
            if callable(plugin):
                plugins[name] = plugin
            else:
                failures[name] = f"{name} has no callable with the name 'plugin'"
    return Report(plugins, failures)
