"""Execute explicitly verified Python fences and reject unclassified ones."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
SKIP_PARTS = {".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "work"}


@dataclass(frozen=True, slots=True)
class Example:
    place: str
    code: str


def markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if not SKIP_PARTS.intersection(path.relative_to(ROOT).parts)
    )


def collect() -> tuple[list[Example], list[str]]:
    examples: list[Example] = []
    errors: list[str] = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for match in FENCE.finditer(text):
            info = match.group(1).strip().split()
            if not info or info[0] not in {"python", "py"}:
                continue
            line = text.count("\n", 0, match.start()) + 1
            place = f"{path.relative_to(ROOT)}:{line}"
            if len(info) != 2 or info[1] not in {"verified", "illustrative"}:
                errors.append(f"{place}: use 'python verified' or 'python illustrative'")
            elif info[1] == "verified":
                examples.append(Example(place, match.group(2)))
    return examples, errors


def failure(example: Example) -> str | None:
    try:
        result = subprocess.run(
            [sys.executable, "-c", example.code],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,  # enough for a busy machine
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"{example.place}: verified example did not end within a minute"
    if result.returncode == 0:
        return None
    detail = result.stderr.strip() or result.stdout.strip()
    return f"{example.place}: verified example failed\n{detail}"


def main() -> int:
    examples, errors = collect()
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        errors += [error for error in pool.map(failure, examples) if error is not None]
    if errors:
        print("\n\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {len(examples)} executable documentation examples.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
