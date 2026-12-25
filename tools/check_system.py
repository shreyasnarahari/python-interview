"""Build every reference release of system/, test it, and run all older clients against it.

Prints which client suite passes with which wheel. The only failures that are allowed are the ones
that system/<release>/contract/breaks.toml announces, and these must happen.
"""

from __future__ import annotations

import os
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from course_layout import RELEASES, ROOT, releases

sys.path.insert(0, str(ROOT))

from tests.packages import PackageError  # noqa: E402
from tests.releases import failures, release, suite  # noqa: E402

type Break = dict[str, set[str]]


def announced(name: str) -> Break:
    """The client tests that a release breaks on purpose, by the release of the client."""
    file = ROOT / "system" / name / "contract" / "breaks.toml"
    found: Break = {}
    if file.is_file():
        for item in tomllib.loads(file.read_text(encoding="utf-8"))["break"]:
            for client, tests in item["tests"].items():
                found.setdefault(client, set()).update(tests)
    return found


def expected_failures(client: str, wheel: str) -> set[str]:
    """What earlier majors have removed stays removed, so breaks add up."""
    later = RELEASES[RELEASES.index(client) + 1 : RELEASES.index(wheel) + 1]
    return set().union(*(announced(name).get(client, set()) for name in later))


def compare(wheel: str, tests: Path) -> set[str]:
    return failures(release(ROOT / "solutions" / "system" / wheel), tests)


def main() -> int:
    names = [item.folder.name for item in releases()]
    runs = {(name, "own tests"): ROOT / "solutions" / "system" / name / "tests" for name in names}
    for position, wheel in enumerate(names):
        runs |= {(wheel, client): suite(client) for client in names[: position + 1]}
    errors: list[str] = []
    try:
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            for name in names:  # one after the other, so that no wheel is built twice
                release(ROOT / "solutions" / "system" / name)
            results = pool.map(lambda run: compare(run[0], runs[run]), runs)
            found = dict(zip(runs, results, strict=True))
    except PackageError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{'wheel':<8}{'own tests':<12}" + "".join(f"clients {name:<8}" for name in names))
    for wheel in names:
        cells = [f"{wheel:<8}"]
        for column in ("own tests", *names):
            if (wheel, column) not in runs:
                continue
            failed = found[wheel, column]
            expected = set() if column == "own tests" else expected_failures(column, wheel)
            text = "ok" if not failed else f"{len(failed)} broken"
            cells.append(f"{text:<{12 if column == 'own tests' else 16}}")
            if failed != expected:
                surprise = ", ".join(sorted(failed ^ expected))
                errors.append(f"{wheel}, {column}: not as announced: {surprise}")
        print("".join(cells).rstrip())
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(runs)} runs. Only what was announced is broken.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
