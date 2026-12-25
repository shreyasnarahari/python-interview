"""Run strict mypy on all course code in one process.

Every module has files with the same names, and mypy refuses two modules called
"solution". Each file is therefore checked through a copy with a unique name.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from course_layout import DEFENCE, ROOT, Exercise, releases

FILES = (
    "conftest.py",
    "tools/*.py",
    "tests/*.py",
    "course/**/experiments/*.py",
    "course/**/contract/*.py",
    "course/*/*/*/starter.py",
    "solutions/*/*/*.py",
    "assessment/**/contract/*.py",
    "assessment/**/starter.py",
    "solutions/assessment/diagnostics/**/*.py",
    "solutions/assessment/timed/**/*.py",
    "interview/**/contract/*.py",
    "interview/**/starter.py",
    "solutions/interview/**/*.py",
    "system/*/contract/*.py",
)
# The examples in these lessons make claims about the checker, so they are checked as well. A line
# that must be an error has a "type: ignore" comment, which strict mode reports if it is unused.
TYPED_LESSONS = ("course/3-engineering/typing/lesson.md",)
FENCE = re.compile(r"^```python verified\n(.*?)^```$", re.MULTILINE | re.DOTALL)
# Writing or repairing the annotations is the exercise in these labs.
UNTYPED_STARTERS = {
    "course/3-engineering/typing/build/starter.py",
    "course/3-engineering/typing/gate/starter.py",
}


def release_errors(release: Exercise) -> str:
    """Check one release: its package, its own tests, and its clients. All have the same names."""
    project = release.solution
    clients = release.folder / "client_tests"
    with tempfile.TemporaryDirectory() as directory:
        result = subprocess.run(
            [sys.executable, "-m", "mypy", "--strict", "--config-file=", "--cache-dir", directory]
            + ["src/streamforge", "tests", *([str(clients)] if clients.is_dir() else [])],
            cwd=project,
            env={**os.environ, "MYPYPATH": str(project / "src")},
            capture_output=True,
            text=True,
            check=False,
        )
    return f"{release.name}:\n{result.stdout}{result.stderr}" if result.returncode else ""


def standalone_files() -> Iterator[Path]:
    for pattern in FILES:
        for path in sorted(ROOT.glob(pattern)):
            if path.relative_to(ROOT).as_posix() not in UNTYPED_STARTERS:
                yield path


def main() -> int:
    search_path = os.pathsep.join(map(str, [ROOT, ROOT / "tools"]))
    with tempfile.TemporaryDirectory() as directory:
        copies: dict[str, str] = {}
        for index, path in enumerate(standalone_files()):
            copy = Path(directory) / f"checked_{index:03}_{path.stem}.py"
            shutil.copyfile(path, copy)
            copies[str(copy)] = path.relative_to(ROOT).as_posix()
        for lesson in TYPED_LESSONS:
            text = (ROOT / lesson).read_text(encoding="utf-8") if (ROOT / lesson).exists() else ""
            for index, code in enumerate(FENCE.findall(text)):
                copy = Path(directory) / f"checked_{900 + index}_example.py"
                copy.write_text(code, encoding="utf-8")
                copies[str(copy)] = f"{lesson}, example {index + 1}"
        originals = {Path(copy).name: original for copy, original in copies.items()}
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--config-file",
                str(ROOT / "pyproject.toml"),
                "--python-version",
                f"{sys.version_info.major}.{sys.version_info.minor}",
                "--cache-dir",
                str(ROOT / ".mypy_cache"),
                "--show-absolute-path",
                *copies,
            ],
            cwd=ROOT,
            env={**os.environ, "MYPYPATH": search_path},
            capture_output=True,
            text=True,
            check=False,
        )
    if result.returncode:
        output = result.stdout + result.stderr
        # The folder may differ from ours: mypy repeats cached errors with their old path.
        output = re.sub(
            r"\S*/(checked_\d+_\w+\.py)", lambda match: originals.get(match[1], match[0]), output
        )
        print(output, file=sys.stderr)
        return 1
    packages = [*releases(), Exercise(DEFENCE)]
    with ThreadPoolExecutor(len(packages)) as pool:
        if errors := [text for text in pool.map(release_errors, packages) if text]:
            print("\n".join(errors), file=sys.stderr)
            return 1
    print(f"Strict type checking passed for {len(copies)} files and {len(packages)} releases.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
