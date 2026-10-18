"""Run every repository quality gate in dependency order."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str]) -> None:
    print(f"\n==> {label}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-packaging", action="store_true")
    args = parser.parse_args()
    run("Check curriculum structure", [sys.executable, "tools/check_curriculum.py"])
    run("Execute verified documentation", [sys.executable, "tools/check_examples.py"])
    run("Strict static typing", [sys.executable, "tools/check_typing.py"])
    run("Lint", [sys.executable, "-m", "ruff", "check", "."])
    run("Reference and project tests", [sys.executable, "-m", "pytest", "-q"])
    if not args.skip_packaging:
        run("Build and install distributions", [sys.executable, "tools/check_packaging.py"])
    print("\nAll curriculum validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
