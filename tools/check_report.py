"""Check a performance report: does the conclusion follow from the raw data that comes with it?

    uv run python tools/check_report.py <folder>

The folder has a report.toml, a profile, and one JSON file for each measurement. The format is
described in docs/performance-reports.md. This tool never measures anything itself. It cannot tell
whether numbers are true, but it reports what is missing, what does not fit together, and
conclusions that the numbers do not support.
"""

from __future__ import annotations

import json
import statistics
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

ENVIRONMENT = ("python", "compiler", "gil", "platform", "cpus", "date")
MIN_SAMPLES = 10
MIN_REJECTED = 2
MIN_WORDS = 10
# An improvement counts only if it shows up in nearly every round, not just in the median.
CONSISTENT = 0.9


class ReportError(ValueError):
    """A part of the report is missing or has the wrong form."""


@dataclass(frozen=True, slots=True)
class Effect:
    """What a candidate has gained compared with its baseline."""

    improvement: float  # 0.25: the median went down by a quarter; negative: it went up
    share_of_rounds: float  # in which the candidate was better

    def counts(self, smallest: float) -> bool:
        return self.improvement >= smallest and self.share_of_rounds >= CONSISTENT

    def __str__(self) -> str:
        return f"{self.improvement:+.1%} in the median, better in {self.share_of_rounds:.0%}"


def effect(baseline: list[float], candidate: list[float]) -> Effect:
    """Compare two variants that were measured in the same rounds. Smaller numbers are better."""
    better = sum(new < old for old, new in zip(baseline, candidate, strict=True))
    ratio = statistics.median(candidate) / statistics.median(baseline)
    return Effect(1 - ratio, better / len(baseline))


def need(table: Mapping[str, Any], key: str, kind: type, where: str) -> Any:
    value = table.get(key)
    if not isinstance(value, kind) or value in ("", [], {}):
        raise ReportError(f"{where}: {key!r} is missing or has the wrong type")
    return value


def need_text(table: Mapping[str, Any], key: str, where: str) -> str:
    text: str = need(table, key, str, where)
    if len(text.split()) < MIN_WORDS:
        raise ReportError(f"{where}: explain {key!r} in at least {MIN_WORDS} words")
    return text


def moment(value: object, where: str) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            pass
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ReportError(f"{where}: the date needs a day, a time and a time zone")
    return value


def read_samples(folder: Path, table: Mapping[str, Any], where: str) -> dict[str, Any]:
    """The measurement of one hypothesis, after checking that it is complete raw data."""
    file = folder / need(table, "measurement", str, where)
    where = f"{where}, {file.name}"
    try:
        found = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReportError(f"{where}: cannot be read: {error}") from None
    if not isinstance(found, dict):
        raise ReportError(f"{where}: must be an object with 'environment' and 'samples'")
    environment = need(found, "environment", dict, where)
    if missing := [key for key in ENVIRONMENT if not str(environment.get(key, "")).strip()]:
        raise ReportError(f"{where}: the environment does not say {', '.join(missing)}")
    samples = need(found, "samples", dict, where)
    rounds = set()
    for name in (need(table, "baseline", str, where), need(table, "candidate", str, where)):
        values = need(samples, name, list, f"{where}, samples")
        if not all(type(value) in (int, float) and value > 0 for value in values):
            raise ReportError(f"{where}: samples of {name!r} must be positive numbers")
        if len(values) < MIN_SAMPLES:
            raise ReportError(f"{where}: {name!r} has {len(values)} samples, not {MIN_SAMPLES}")
        if len(set(values)) < len(values) / 2:
            raise ReportError(f"{where}: samples of {name!r} repeat; give the raw numbers")
        rounds.add(len(values))
    if len(rounds) > 1:
        raise ReportError(f"{where}: both variants need the same number of rounds")
    return found


def hypothesis_errors(
    table: Mapping[str, Any], found: Mapping[str, Any], smallest: float, where: str
) -> tuple[Effect, list[str]]:
    need_text(table, "statement", where)
    samples = found["samples"]
    seen = effect(samples[table["baseline"]], samples[table["candidate"]])
    expected = "confirmed" if seen.counts(smallest) else "rejected"
    verdict = need(table, "verdict", str, where)
    if verdict not in ("confirmed", "rejected"):
        raise ReportError(f"{where}: the verdict is 'confirmed' or 'rejected'")
    if verdict != expected:
        return seen, [f"{where}: called {verdict}, but the data says {expected}: {seen}"]
    return seen, []


def check_profile(folder: Path, report: Mapping[str, Any]) -> datetime:
    profile = need(report, "profile", dict, "report.toml")
    file = folder / need(profile, "file", str, "profile")
    if not file.is_file() or len(file.read_text(encoding="utf-8").splitlines()) < 5:
        raise ReportError(f"profile: {file.name} is missing or empty")
    need(profile, "command", str, "profile")
    need_text(profile, "finding", "profile")
    return moment(profile.get("date"), "profile")


def report_errors(folder: Path) -> list[str]:
    """Everything that is wrong with a report. An empty list means that it is accepted."""
    try:
        report = tomllib.loads((folder / "report.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"report.toml cannot be read: {error}"]
    errors: list[str] = []
    try:
        need_text(report, "question", "report.toml")
        decision = need(report, "decision", dict, "report.toml")
        smallest = need(decision, "smallest_effect", float, "decision")
        if not 0.01 <= smallest <= 0.5:
            raise ReportError("decision: 'smallest_effect' must be between 0.01 and 0.5")
        tables = need(report, "hypothesis", list, "report.toml")
    except ReportError as error:
        return [str(error)]

    profiled: datetime | None = None
    try:
        profiled = check_profile(folder, report)
    except ReportError as error:
        errors.append(str(error))

    effects: dict[str, Effect] = {}
    confirmed: set[str] = set()
    rejected: set[str] = set()
    known: list[object] = []
    for number, table in enumerate(tables, 1):
        where = f"hypothesis {table.get('id', number)}"
        try:
            name = need(table, "id", str, where)
            found = read_samples(folder, table, where)
            effects[name], problems = hypothesis_errors(table, found, smallest, where)
            if found["samples"] in known:
                problems.append(f"{where}: has the same samples as another one; measure it itself")
            known.append(found["samples"])
            date = moment(found["environment"]["date"], where)
            if profiled is not None and date <= profiled:
                problems.append(f"{where}: was measured before the profile; profile first")
        except ReportError as error:
            errors.append(str(error))
            continue
        errors += problems
        (confirmed if table["verdict"] == "confirmed" else rejected).add(name)
    if len(rejected) < MIN_REJECTED:
        errors.append(f"needs {MIN_REJECTED} measured and rejected hypotheses, has {len(rejected)}")
    return errors + decision_errors(decision, confirmed, effects)


def decision_errors(
    decision: Mapping[str, Any], confirmed: set[str], effects: Mapping[str, Effect]
) -> list[str]:
    try:
        change = need(decision, "change", str, "decision")
        need_text(decision, "because", "decision")
    except ReportError as error:
        return [str(error)]
    if not confirmed:
        if change == "none":
            return []
        return [f"decision: no hypothesis was confirmed, so the change is 'none', not {change!r}"]
    best = max(confirmed, key=lambda name: effects[name].improvement)
    if change != best:
        return [f"decision: the data supports {best!r} ({effects[best]}), not {change!r}"]
    return []


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: check_report.py <folder with a report.toml>", file=sys.stderr)
        return 2
    if errors := report_errors(Path(sys.argv[1])):
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("The report is complete, and its decision follows from its data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
