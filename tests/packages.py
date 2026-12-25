"""Build a project, install its wheel into an empty environment, and use it there."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from email import message_from_bytes
from email.message import Message
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

_WORKSPACE = TemporaryDirectory(prefix="contract-packages-")
_GENERATED = shutil.ignore_patterns("build", "dist", "*.egg-info", "__pycache__")


class PackageError(Exception):
    """A tool could not build or install the project. The message is its output."""


def run(command: Sequence[str | Path], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a command without any trace of this repository in its environment."""
    hidden = {"PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "MYPYPATH"}
    clean = {name: value for name, value in os.environ.items() if name not in hidden}
    return subprocess.run(
        command, cwd=cwd, env=clean, capture_output=True, text=True, timeout=60, check=False
    )


def _must(cwd: Path, *command: str | Path) -> None:
    result = run(command, cwd)
    if result.returncode:
        raise PackageError(f"$ {' '.join(map(str, command))}\n{result.stdout}{result.stderr}")


def new_folder() -> Path:
    return Path(mkdtemp(dir=_WORKSPACE.name))


@cache
def build(project: Path, *, from_sdist: bool = False) -> Path:
    """Build a wheel: directly, or from a source distribution, which takes twice as long."""
    folder = new_folder()
    if not (project / "pyproject.toml").is_file():
        raise PackageError(f"there is no pyproject.toml in {project}")
    shutil.copytree(project, folder / "source", ignore=_GENERATED)
    direct = () if from_sdist else ("--wheel",)
    builder = (sys.executable, "-m", "build", "--no-isolation", *direct)
    _must(folder, *builder, "--outdir", folder / "dist", folder / "source")
    [wheel] = (folder / "dist").glob("*.whl")
    return wheel


@dataclass(frozen=True)
class Installed:
    """A project that was installed from its wheel. Commands run in an empty folder."""

    wheel: Path
    environment: Path
    folder: Path

    @property
    def files(self) -> set[str]:
        return set(zipfile.ZipFile(self.wheel).namelist())

    @property
    def metadata(self) -> Message:
        archive = zipfile.ZipFile(self.wheel)
        [name] = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        return message_from_bytes(archive.read(name))

    @property
    def python(self) -> Path:
        return self.environment / "bin" / "python"

    @property
    def site_packages(self) -> Path:
        [folder] = (self.environment / "lib").glob("python*/site-packages")
        return folder

    def run(self, *command: str) -> subprocess.CompletedProcess[str]:
        """Run "python ..." or a command that the package has installed."""
        program = self.environment / "bin" / command[0]
        if not program.exists():
            raise PackageError(f"the package installed no command {command[0]!r}")
        return run([program, *command[1:]], self.folder)


def install(
    project: Path,
    *,
    python: str | Path = sys.executable,
    links: Path | None = None,
    tools: Sequence[str] = (),
    from_sdist: bool = False,
    extra: Sequence[Path] = (),
) -> Installed:
    """Build and install a project. It gets its dependencies from links, and never from an index.

    "tools" are extra packages from the index, such as pytest. "extra" are other projects, which are
    built and installed together with this one.
    """
    wheel, folder = build(project, from_sdist=from_sdist), new_folder()
    environment = folder / "environment"
    _must(folder, "uv", "venv", "--quiet", "--python", python, environment)
    # Contracts change installed files. By default these can be links into the cache of uv, and then
    # the change would come back in every later installation, also outside of this repository.
    interpreter = environment / "bin" / "python"
    pip = ("uv", "pip", "install", "--quiet", "--link-mode", "copy", "--python", interpreter)
    find = () if links is None else ("--find-links", links)
    _must(folder, *pip, "--no-index", *find, wheel, *map(build, extra))
    if tools:
        _must(folder, *pip, *tools)
    empty = folder / "empty"
    empty.mkdir()
    return Installed(wheel, environment, empty)


@cache
def installed(project: Path, *, from_sdist: bool = False) -> Installed:
    """The same as install(), but only once for each project."""
    return install(project, from_sdist=from_sdist)


def find_python(version: str) -> str | None:
    """The path of an interpreter that is already on this machine."""
    result = run(["uv", "python", "find", "--no-python-downloads", version], Path(_WORKSPACE.name))
    return result.stdout.strip() or None if result.returncode == 0 else None
