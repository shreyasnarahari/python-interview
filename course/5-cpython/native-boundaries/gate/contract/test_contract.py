import hashlib
import json
import re
import statistics
import tomllib
from pathlib import Path
from typing import Any

import pytest

import check_report
from tests.native import SANITIZER, compiled, output, with_faults

NAMES = ("python", "ctypes", "c")
# The numbers of wheels, in a form that you cannot read by accident: sorted by name, with spaces.
WHEELS = "cf0ed48537bb2c35a4ebff22eb2cdec01383332da341a2c8355669fe300b8810"
START = """
import sys
sys.path.insert(0, {folder!r})
import mask_ctypes, mask_native, mask_python
versions = {{
    "python": mask_python.mask,
    "ctypes": mask_ctypes.load(mask_native.__file__),
    "c": mask_native.mask,
}}
def expected(data, key):
    return bytes(byte ^ key[number % 4] for number, byte in enumerate(data))
"""


def start(folder: Path) -> str:
    return START.format(folder=str(folder))


@pytest.fixture
def source(subject_path: Path) -> Path:
    file = subject_path / "mask_native.c"
    assert file.is_file(), "there is no mask_native.c"
    return file


@pytest.fixture
def report(subject_path: Path) -> Any:
    return tomllib.loads((subject_path / "report.toml").read_text(encoding="utf-8"))


def test_all_versions_agree(subject_path: Path, source: Path) -> None:
    code = """
import random
chance = random.Random(3)
cases = [(b"", b"abcd"), (b"\\0" * 9, b"\\0\\1\\0\\0"), (b"abcd" * 3, b"abcd")]
cases += [(b"a\\0b", b"\\0" * 4)]
cases += [(chance.randbytes(size), chance.randbytes(4)) for size in [*range(70), 4_097, 100_000]]
for name, mask in versions.items():
    for data, key in cases:
        result = mask(data, key)
        assert type(result) is bytes, name
        assert result == expected(data, key), (name, data[:20], key)
"""
    output(compiled(source), start(subject_path) + code)


def test_wrong_keys(subject_path: Path, source: Path) -> None:
    code = """
for name, mask in versions.items():
    for key in (b"", b"abc", b"abcde"):
        try:
            mask(b"some data", key)
        except ValueError:
            continue
        raise AssertionError(f"{name} accepts the key {key!r}")
"""
    output(compiled(source), start(subject_path) + code)


def test_native_code_is_safe(subject_path: Path, source: Path) -> None:
    sizes = """
import random
for size in range(200):
    data = random.randbytes(size)
    for mask in versions.values():
        assert mask(data, b"wxyz") == expected(data, b"wxyz")
"""
    output(compiled(source, *SANITIZER), start(subject_path) + sizes, sanitized=True)
    faults = """
import ctypes
left = ctypes.c_long.in_dll(ctypes.PyDLL(mask_native.__file__), "contract_faults_left")
data, key = b"some data" * 50, b"wxyz"
for number in range(100):
    left.value = number
    try:
        mask_native.mask(data, key)
    except MemoryError:
        continue
    if left.value < 0:
        sys.exit(f"allocation {number} has failed, and nobody has noticed")
    break
left.value = -1
before, blocks = sys.getrefcount(data), sys.getallocatedblocks()
for _ in range(500):
    mask_native.mask(data, key)
    try:
        mask_native.mask(data, b"")
    except ValueError:
        pass
assert sys.getrefcount(data) == before and sys.getallocatedblocks() - blocks < 50
print(number)
"""
    assert int(output(with_faults(source), start(subject_path) + faults)) >= 1
    text = source.read_text(encoding="utf-8")
    assert re.search(r"Py_mod_gil\s*,\s*Py_MOD_GIL_NOT_USED|SetGIL\(", text)


def test_the_report_is_accepted(subject_path: Path) -> None:
    assert check_report.report_errors(subject_path) == []
    profile = tomllib.loads((subject_path / "report.toml").read_text("utf-8"))["profile"]["file"]
    assert "mask_slowly" in (subject_path / profile).read_text(encoding="utf-8")


def test_the_costs_follow_from_the_samples(subject_path: Path, report: Any) -> None:
    found = json.loads((subject_path / "costs.json").read_text(encoding="utf-8"))
    assert set(check_report.ENVIRONMENT) <= found["environment"].keys()
    medians: dict[str, dict[int, float]] = {name: {} for name in NAMES}
    for label, samples in found["samples"].items():
        name, size = label.split()
        assert len(samples) >= check_report.MIN_SAMPLES and len(set(samples)) > len(samples) / 2
        medians[name][int(size)] = statistics.median(samples) * 1e9
    for name, times in medians.items():
        small, large = min(times), max(times)
        assert large >= 1000 * small, f"{name}: the sizes are too close together"
        per_byte = (times[large] - times[small]) / (large - small)
        per_call = times[small] - small * per_byte
        costs = report["costs"][name]
        assert costs["per_byte_ns"] == pytest.approx(per_byte, rel=0.05), name
        assert costs["per_call_ns"] == pytest.approx(per_call, rel=0.05, abs=5), name


def test_the_wheels_are_counted(report: Any) -> None:
    wheels = report["wheels"]
    assert sorted(wheels) == ["c", "c_stable", "ctypes", "python"]
    text = " ".join(str(wheels[name]) for name in sorted(wheels))
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert digest == WHEELS, "at least one of the four numbers is wrong"


def test_the_recommendation(report: Any) -> None:
    recommendation = report["recommendation"]
    assert recommendation["use"] in NAMES
    assert len(recommendation["because"].split()) >= 25
    if recommendation["use"] != "python":
        confirmed = {
            table["candidate"] for table in report["hypothesis"] if table["verdict"] == "confirmed"
        }
        assert recommendation["use"] in confirmed, "your own data does not support this"
