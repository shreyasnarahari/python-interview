"""Run the reproducible Project 3 benchmark from the repository root."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "projects" / "03-performance-investigation" / "solution" / "src"


def main() -> int:
    environment = os.environ.copy()
    existing = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = str(SOURCE) if not existing else f"{SOURCE}{os.pathsep}{existing}"
    subprocess.run(
        [sys.executable, "-m", "performance_lab.benchmark", *sys.argv[1:]],
        cwd=ROOT,
        env=environment,
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
