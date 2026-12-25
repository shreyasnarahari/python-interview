"""Re-test every version-specific claim on this interpreter, and check that lessons cite them."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from course_layout import ROOT, for_this_version, version_key

CATEGORIES = {"language", "stdlib", "cpython", "ecosystem", "historical"}
REQUIRED = {"id", "statement", "category", "source", "probe", "expect"}
OPTIONAL = {"imports", "setup", "platform"}
# Where CPython implements it. check_sources.py looks there; that needs the network.
SOURCE_REFERENCE = {"tag", "path", "symbol"}
RELEASE_TAG = re.compile(r"v3\.\d+\.\d+")
CITATION = re.compile(r"\[claim:([a-z0-9.-]+)\]")
RUNNER = """
import json, sys
spec, scope = json.load(sys.stdin), {}
for name in spec["imports"]:
    exec(f"import {name}", scope)
exec(spec["setup"], scope)
print(json.dumps(eval(spec["probe"], scope), default=repr))
"""


@dataclass(frozen=True, slots=True)
class Claim:
    file: str
    id: str
    probe: str
    expect: dict[str, object]
    imports: tuple[str, ...]
    setup: str
    platform: str | None


def load_claims(path: Path, root: Path) -> tuple[list[Claim], list[str]]:
    file = path.relative_to(root).as_posix()
    claims: list[Claim] = []
    errors: list[str] = []
    for entry in tomllib.loads(path.read_text(encoding="utf-8")).get("claim", []):
        name = f"{file}: {entry.get('id', '(claim without an id)')}"
        if missing := REQUIRED - entry.keys():
            errors.append(f"{name}: missing {', '.join(sorted(missing))}")
            continue
        if unknown := entry.keys() - REQUIRED - OPTIONAL - SOURCE_REFERENCE:
            errors.append(f"{name}: unknown key {', '.join(sorted(unknown))}")
        if entry["category"] == "cpython" and "tag" not in entry:
            errors.append(f"{name}: say where CPython does this, with tag, path and symbol")
        if reference := entry.keys() & SOURCE_REFERENCE:
            if reference != SOURCE_REFERENCE:
                errors.append(f"{name}: tag, path and symbol belong together")
            elif not RELEASE_TAG.fullmatch(entry["tag"]):
                errors.append(f"{name}: the tag must name a release, such as v3.15.3")
        if entry["category"] not in CATEGORIES:
            errors.append(f"{name}: unknown category {entry['category']!r}")
        if not str(entry["source"]).startswith("https://"):
            errors.append(f"{name}: the source must be an https link")
        claims.append(
            Claim(
                file,
                entry["id"],
                entry["probe"],
                entry["expect"],
                tuple(entry.get("imports", ())),
                entry.get("setup", ""),
                entry.get("platform"),
            )
        )
    return claims, errors


def observe(claim: Claim) -> object:
    """Run the probe in a fresh interpreter. Tuples come back as lists, as in TOML."""
    spec = {"imports": claim.imports, "setup": claim.setup, "probe": claim.probe}
    result = subprocess.run(
        [sys.executable, "-c", RUNNER],
        input=json.dumps(spec),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip().splitlines()[-1])
    return json.loads(result.stdout.splitlines()[-1])


def probe_error(claim: Claim) -> str | None:
    if claim.platform not in (None, sys.platform):
        return None
    name = f"{claim.file}: {claim.id}"
    try:
        expected = for_this_version(claim.expect)
    except KeyError:
        return f"{name}: no expected value for Python {version_key()}; review the claim"
    try:
        observed = observe(claim)
    except (RuntimeError, subprocess.TimeoutExpired) as error:
        return f"{name}: the probe failed: {error}"
    # Compare as JSON text, because True == 1 in Python.
    if json.dumps(observed) != json.dumps(expected):
        return f"{name}: expected {expected!r} on Python {version_key()}, observed {observed!r}"
    return None


def citation_errors(claims: Iterable[Claim], lessons: dict[str, str]) -> list[str]:
    known = [claim.id for claim in claims]
    repeated = sorted({name for name in known if known.count(name) > 1})
    errors = [f"claim {name} is defined more than once" for name in repeated]
    cited: set[str] = set()
    for file, text in lessons.items():
        ids = set(CITATION.findall(text))
        cited |= ids
        errors += [f"{file}: cites unknown claim {name}" for name in sorted(ids - set(known))]
    errors += [f"claim {name} is never cited" for name in sorted(set(known) - cited)]
    return errors


def check(root: Path) -> tuple[int, list[str]]:
    claims: list[Claim] = []
    errors: list[str] = []
    for path in sorted((root / "course").glob("*/*/claims.toml")):
        found, problems = load_claims(path, root)
        claims += found
        errors += problems
    lessons = {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted((root / "course").glob("*/*/lesson.md"))
    }
    errors += citation_errors(claims, lessons)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        errors += [error for error in pool.map(probe_error, claims) if error is not None]
    return len(claims), errors


def main() -> int:
    count, errors = check(ROOT)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {count} claims on Python {version_key()}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
