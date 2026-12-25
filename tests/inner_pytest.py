"""Run the tests that a learner wrote, in a process of their own, and read the results."""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path


def run_tests(folder: Path, *options: str, seconds: float = 50) -> dict[str, str]:
    """Run pytest in a folder. Map each test, with its parameters, to its outcome.

    The outcome is "passed", "failed" or "skipped". A test that hangs counts as failed, and so
    does everything if pytest cannot collect the tests. "seconds" is only the last resort: use
    this function in tests that are marked with a longer timeout than that.
    """
    report = folder / "report.xml"
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--timeout=3"]
    command += ["--rootdir", str(folder), f"--junitxml={report}", *options]
    try:
        result = subprocess.run(
            command, cwd=folder, capture_output=True, text=True, timeout=seconds, check=False
        )
    except subprocess.TimeoutExpired:
        return {"pytest did not end": "failed"}
    if not report.exists():
        return {f"pytest wrote no report:\n{result.stdout}{result.stderr}": "failed"}
    found: dict[str, str] = {}
    for case in ElementTree.parse(report).iter("testcase"):
        tags = {child.tag for child in case}
        outcome = "skipped" if "skipped" in tags else "passed"
        found[case.get("name", "?")] = "failed" if tags & {"failure", "error"} else outcome
    return found
