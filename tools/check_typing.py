"""Run strict mypy without colliding same-named curriculum solution modules."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(path: Path, cwd: Path, extra_env: dict[str, str] | None = None) -> list[str]:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    target = str(path.relative_to(cwd)) if path.is_relative_to(cwd) else str(path)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--config-file",
            str(ROOT / "pyproject.toml"),
            "--cache-dir",
            str(ROOT / ".mypy_cache"),
            target,
        ],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return [] if result.returncode == 0 else [f"{path}:\n{result.stdout}{result.stderr}"]


def targets() -> Iterable[tuple[Path, Path, dict[str, str] | None]]:
    for path in sorted((ROOT / "curriculum").glob("*/*/solution/solution.py")):
        yield path, path.parent, None
    for path in sorted((ROOT / "tools").glob("*.py")):
        yield path, ROOT, None
    for source in sorted((ROOT / "projects").glob("*/solution/src")):
        if source.is_dir():
            yield source, source, {"MYPYPATH": str(source)}


def main() -> int:
    errors: list[str] = []
    count = 0
    for path, cwd, env in targets():
        count += 1
        errors.extend(check(path, cwd, env))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Strict type checking passed for {count} targets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
