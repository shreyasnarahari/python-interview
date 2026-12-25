import hashlib
import json
import statistics
import tomllib
from pathlib import Path
from typing import Any

import pytest

from check_report import ENVIRONMENT, MIN_SAMPLES

WAYS = ("serial", "threads", "processes", "interpreters")
WORKLOADS = {"compute", "wait", "tiny", "large"}
KINDS = ("bytes", "generator", "list", "lock", "memoryview", "object")
# What happens to these when they are sent, in a form that you cannot read by accident: the answers
# in the order of KINDS, joined by commas.
SHARED = "738dbe5b4bb8617d9ef17913011e83a2f7abf458d6e363ca439c5ec88d268639"


@pytest.fixture
def record(subject_path: Path) -> Any:
    return tomllib.loads((subject_path / "decision.toml").read_text(encoding="utf-8"))


def samples(folder: Path, file: str, *, gil: str) -> dict[str, list[float]]:
    """The raw data of one workload, after checking that it is complete."""
    found = json.loads((folder / file).read_text(encoding="utf-8"))
    environment = found["environment"]
    missing = [key for key in ENVIRONMENT if not str(environment.get(key, "")).strip()]
    assert missing == [], f"{file} does not say where it was measured"
    assert environment["gil"] == gil, f"{file} was measured with the GIL {environment['gil']}"
    times: dict[str, list[float]] = {way: found["samples"][way] for way in WAYS}
    rounds = {len(values) for values in times.values()}
    assert len(rounds) == 1 and min(rounds) >= MIN_SAMPLES, f"{file} needs ten complete rounds"
    for way, values in times.items():
        assert min(values) > 0 and len(set(values)) > len(values) / 2, f"{file}, {way}: raw data?"
    return times


def clear_winner(times: dict[str, list[float]]) -> str | None:
    best = min(times, key=lambda way: statistics.median(times[way]))
    for way, values in times.items():
        if way == best:
            continue
        better = sum(a < b for a, b in zip(times[best], values, strict=True)) / len(values)
        if statistics.median(times[best]) > 0.95 * statistics.median(values) or better < 0.8:
            return None
    return best


def test_the_data_is_complete(subject_path: Path, record: Any) -> None:
    measurements = record["measurements"]
    assert set(measurements["normal"]) == WORKLOADS
    assert "compute" in measurements["free_threaded"]
    seen = [samples(subject_path, file, gil="on") for file in measurements["normal"].values()]
    seen += [
        samples(subject_path, file, gil="off") for file in measurements["free_threaded"].values()
    ]
    assert all(seen.count(times) == 1 for times in seen), "the same data appears twice"


def test_the_winners_follow_from_the_data(subject_path: Path, record: Any) -> None:
    expected: dict[str, set[str]] = {way: set() for way in WAYS}
    for workload, file in record["measurements"]["normal"].items():
        if (winner := clear_winner(samples(subject_path, file, gil="on"))) is not None:
            expected[winner].add(workload)
    assert {way: set(record["wins"][way]) for way in WAYS} == expected


def test_the_speedup_of_threads(subject_path: Path, record: Any) -> None:
    for build, gil in (("normal", "on"), ("free_threaded", "off")):
        times = samples(subject_path, record["measurements"][build]["compute"], gil=gil)
        speedup = statistics.median(times["serial"]) / statistics.median(times["threads"])
        assert record["speedup"][f"threads_{build}"] == pytest.approx(speedup, rel=0.03), build


def test_what_can_be_shared(record: Any) -> None:
    shared = record["shared"]
    assert set(shared) == set(KINDS)
    assert set(shared.values()) <= {"same memory", "copy", "error"}
    digest = hashlib.sha256(",".join(shared[kind] for kind in KINDS).encode()).hexdigest()
    assert digest == SHARED, "at least one answer is wrong; try each of them"


def test_the_decision(record: Any) -> None:
    decision = record["decision"]
    assert decision["use"] in WAYS
    assert len(decision["because"].split()) >= 40
    assert len(decision["limits"]) >= 2
    assert all(len(limit.split()) >= 5 for limit in decision["limits"])
    # The service runs with a GIL and has to compute, so threads cannot make it any faster.
    assert decision["use"] != "threads", "look at the speed-up of threads on the normal build"
