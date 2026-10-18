"""Execute explicitly verified Python fences and reject unclassified ones."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
SKIP_PARTS = {".git", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache"}


def markdown_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if not SKIP_PARTS.intersection(path.relative_to(ROOT).parts)
    )


def main() -> int:
    errors: list[str] = []
    verified = 0
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(ROOT)
        for match in FENCE.finditer(text):
            info = match.group(1).strip().split()
            if not info or info[0] not in {"python", "py"}:
                continue
            line = text.count("\n", 0, match.start()) + 1
            if len(info) != 2 or info[1] not in {"verified", "illustrative"}:
                errors.append(f"{relative}:{line}: use 'python verified' or 'python illustrative'")
                continue
            if info[1] == "illustrative":
                continue
            result = subprocess.run(
                [sys.executable, "-c", match.group(2)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if result.returncode:
                detail = result.stderr.strip() or result.stdout.strip()
                errors.append(f"{relative}:{line}: verified example failed\n{detail}")
            else:
                verified += 1
    if errors:
        print("\n\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {verified} executable documentation examples.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
