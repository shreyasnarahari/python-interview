"""Compile a C extension in several ways, and use it in a process that is allowed to crash."""

from __future__ import annotations

import shutil
import subprocess
import sys
import sysconfig
from functools import cache
from pathlib import Path

import pytest

from tests.packages import new_folder, run

FAULTS = Path(__file__).with_name("native_support") / "faults.h"
WARNINGS = (
    "-Wall",
    "-Wextra",
    "-Werror",
    "-Wno-unused-parameter",
    "-Wno-missing-field-initializers",
)
SANITIZER = ("-fsanitize=address", "-fno-omit-frame-pointer", "-O1")


def compiler() -> str:
    found = shutil.which("cc")
    if found is None:
        pytest.skip("this exercise needs a C compiler that is called cc")
    return found


@cache
def compiled(source: Path, *options: str) -> Path:
    """Compile one file to an extension module of the same name, in a folder of its own."""
    folder = new_folder()
    target = folder / f"{source.stem}{sysconfig.get_config_var('EXT_SUFFIX')}"
    include = f"-I{sysconfig.get_path('include')}"
    command = [compiler(), "-shared", "-fPIC", "-g", "-O2", *WARNINGS, *options, include]
    result = run([*command, source, "-o", target], folder)
    if result.returncode:
        pytest.fail(f"it does not compile:\n{result.stderr}", pytrace=False)
    return folder


def with_faults(source: Path) -> Path:
    """The extension with a counter that makes its n-th allocation fail; see faults.h."""
    return compiled(source, "-include", str(FAULTS))


@cache
def sanitizer_library() -> str:
    result = subprocess.run(
        [compiler(), "-print-file-name=libasan.so"], capture_output=True, text=True, check=False
    )
    path = Path(result.stdout.strip())
    if not path.is_absolute() or sys.platform != "linux":
        pytest.skip("the address sanitizer is not available here")
    return str(path.resolve())


def python(folder: Path, code: str, *, sanitized: bool = False) -> subprocess.CompletedProcess[str]:
    """Run code that can import the extension in the folder. A crash gives a negative exit code."""
    command: list[str | Path] = [sys.executable, "-c", code]
    if sanitized:
        settings = [f"LD_PRELOAD={sanitizer_library()}", "ASAN_OPTIONS=detect_leaks=0"]
        if not sysconfig.get_config_var("Py_GIL_DISABLED"):
            # Every object gets memory of its own, which the sanitizer can watch. Free-threaded
            # builds work with their own allocator only.
            settings.append("PYTHONMALLOC=malloc")
        command = ["env", *settings, *command]
    return run(command, folder)


def output(folder: Path, code: str, *, sanitized: bool = False) -> str:
    """The same, but it must succeed. Returns what it has printed."""
    result = python(folder, code, sanitized=sanitized)
    if result.returncode:
        text = f"exit code {result.returncode}\n{result.stdout[-1500:]}{result.stderr[-2500:]}"
        pytest.fail(text, pytrace=False)
    return result.stdout.strip()
