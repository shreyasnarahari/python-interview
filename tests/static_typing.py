"""Check a submission and a file that uses it with a strict type checker."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

REJECTED = "# rejected"
_ERROR = re.compile(r"^(submission|usage)\.py:(\d+): error: (.*)$", re.MULTILINE)
# Shared by all calls in this process: only the first one has to read the library stubs.
_CACHE = TemporaryDirectory(prefix="contract-mypy-")


def mypy_report(submission: Path, usage: str, folder: Path) -> list[str]:
    """Return where strict mypy and the expectations disagree.

    A line in "usage" that must be an error ends in "# rejected". The text of the error does not
    matter, because it differs between correct solutions.
    """
    (folder / "submission.py").write_text(submission.read_text("utf-8"), encoding="utf-8")
    (folder / "usage.py").write_text(usage, encoding="utf-8")
    command = [sys.executable, "-m", "mypy", "--strict", "--config-file="]
    command += [f"--cache-dir={_CACHE.name}", "submission.py", "usage.py"]
    result = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=False)
    if result.returncode not in (0, 1):
        return [f"mypy could not run: {result.stdout}{result.stderr}"]

    lines = usage.splitlines()
    expected = {number for number, line in enumerate(lines, 1) if line.endswith(REJECTED)}
    report: list[str] = []
    found: set[int] = set()
    for file, number, message in _ERROR.findall(result.stdout):
        if file == "submission":
            report.append(f"in your file, line {number}: {message}")
            continue
        found.add(int(number))
        if int(number) not in expected:
            report.append(f"rejects a correct use: {lines[int(number) - 1].strip()!r} ({message})")
    for number in sorted(expected - found):
        code = lines[number - 1].removesuffix(REJECTED).strip()
        report.append(f"accepts a wrong use: {code!r}")
    return report


def ways_around_typing(submission: Path) -> set[str]:
    """Find what switches the checker off: Any, cast, ignore comments, missing annotations."""
    source = submission.read_text(encoding="utf-8")
    tree = ast.parse(source)
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    found = names & {"Any", "cast"}
    if re.search(r"#\s*(type:\s*ignore|mypy:)", source):
        found.add("an ignore comment")
    return found
