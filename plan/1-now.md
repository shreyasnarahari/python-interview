# Stage 1 (Now): stop teaching wrong things

**Start a new session with:** "Read `plan/1-now.md` and carry it out."
**Next stage:** `plan/2-next.md`, which begins by reading the handoff record at the end of this file.

## 1. Goal

After this stage, a green check means something. Every lab rejects known-wrong answers, every reference solution is correct, every version claim touched here is true, and CI is green on the versions the repo says it supports.

**In scope:** the version update, reference bugs, the lab test harness, leaked answers, tooling gaps, CI.
**Out of scope:** new units, longer lessons, mastery gates, moving folders, new projects. Those are stages 2 and 3. Do not start them here.

## 2. What you need to know

The repo is a Python course: 27 modules under `curriculum/<stage>/<module>/`, four projects, an interview track, and validation scripts in `tools/`. "4.4" means stage folder 04, module 04.

A review on 24 December 2026 found the following. All of it was measured, not guessed.

- Deliberately wrong solutions passed in all 14 labs and all 4 project starters where they were tried.
- Four reference solutions had real bugs (2.2, 4.2, 4.4, Project 2), and Project 1 crashed on invalid UTF-8.
- CI on `main` has failed since commit `88fe793`, on 3.14 and on the free-threaded job.
- Eleven lessons print most or all of their own lab answer.
- Emptying a lesson and all 27 lab tests left the structure, example, lint and curriculum-test checks green.

### Decisions already made

- 3.12 stays the minimum version. 3.15 is the default development version.
- Version-specific features are taught as labelled additions, never as the baseline.
- One contract suite per lab replaces the duplicated lab and solution tests.
- Free-threaded CI uses **3.14t** and is required. 3.15t waits: the locked `hypothesis` has no 3.15t wheel, so it needs a Rust build.

### Working rules

- Do not commit or push unless the user asks.
- Try risky changes in a scratch clone, not in the working tree.
- Run independent checks in parallel. The checks in this plan take seconds each.
- Python code fences in any Markdown file must say `python verified` or `python illustrative`, or `tools/check_examples.py` fails.

## 3. Entry checks

Run these first. If a result differs, find out why before changing anything.

```bash
git status --short            # expected: the 9 files below, plus plan/
git log -1 --format=%h        # 88fe793, unless the user has committed since
cat .python-version           # 3.15
uv sync --extra dev --python 3.15
uv run python tools/validate.py   # expected: "All curriculum validation passed."
```

The user's own uncommitted edits, made with the Python update: `.python-version`, `.github/workflows/ci.yml`, `README.md`, `docs/python-version-policy.md`, `projects/03-performance-investigation/solution/investigation.md`, `projects/04-capstone-plugin-package/README.md`, and in module 5.1 `lesson.md`, `lab/test_lab.py` and `solution/test_solution.py`.

**Ask the user first:** should those edits be committed on their own before you start? Recommended, so this stage has a clean diff.

## 4. Work items

Do them in this order. Item B comes before C and D because it proves the fixes.

### A. Finish the version update

| # | File | Change |
|---|---|---|
| A1 | `projects/03-…/solution/investigation.md` | The command says 3.15, but the environment line and every number are from 3.12.15. Re-run on 3.15.3 and replace them all. |
| A2 | `projects/03-…/solution/src/performance_lab/benchmark.py` | It times all slow samples, then all fast ones. Interleave them before re-running A1. The repo's own exercise D5 asks for this. |
| A3 | 5.1 `lesson.md` | The new `LOAD_FAST_BORROW` sentence is too broad. Use the text below. |
| A4 | 5.2 `lesson.md`, `references.md` | It says 3.14 "introduced incremental collection changes" and omits that they were reverted. Use the text below. |
| A5 | 6.3 `lesson.md` and tests | The executor claim is false by default on free-threaded builds. Use the text and test below. |
| A6 | 4.2 `lesson.md` | Say that `forkserver` replaced `fork` as the default on Linux in 3.14. |
| A7 | 4.5 `lesson.md` | Name versions: experimental in 3.13, officially supported from 3.14 (PEP 779). |
| A8 | 4.1, 5.3, 5.5 `lesson.md` | They name no version. State which versions each CPython claim was checked on, or reword it as a language rule. |
| A9 | `tools/check_typing.py` | Add `"--python-version", f"{sys.version_info.major}.{sys.version_info.minor}"` to the mypy command, so each CI leg checks its own version. |

For A1, let the conclusion follow the new data. If the CPU result changes, rewrite the decision section too.

**A3 text:**

> For `return value`, CPython 3.12 and 3.13 emit `LOAD_FAST`, while 3.14 and 3.15 emit `LOAD_FAST_BORROW`. The borrowed form is used only in some positions: `other = value` still emits `LOAD_FAST` on 3.14 and 3.15.

**A4 text:**

> CPython 3.14.0–3.14.4 shipped an incremental collector. 3.14.5 returned to the generational collector used in 3.13, and 3.15 uses that one too. `gc.get_threshold()` shows the difference: `(2000, 10, 0)` on 3.14.4, and `(2000, 10, 10)` on 3.14.11 and 3.15.3.

**A5 text:**

> On default builds, `loop.run_in_executor(...)` does not pass on the caller's context. On free-threaded builds, `sys.flags.thread_inherit_context` is on by default from 3.14, so a new thread copies the context of whoever *started* it. A pool worker therefore keeps the context from its creation, not from each submission: the second request can log the first request's ID. Pass `copy_context().run` explicitly in both cases.

Observed with a one-worker pool and two requests, `first` then `second`:

| Build | Pool created inside the first request | Pool created before any request |
|---|---|---|
| 3.13.18, 3.15.3 | `None`, `None` | `None`, `None` |
| 3.14.8t, 3.15.3t | `first`, `first` | `None`, `None` |

**A5 test.** Start the worker before binding the request ID, so the result is the same on every build. In `test_thread_executor_context_is_explicit`, the body becomes:

```python illustrative
loop = asyncio.get_running_loop()
with ThreadPoolExecutor(max_workers=1) as pool:
    # Start the worker first: it can only inherit the context of its creation.
    await loop.run_in_executor(pool, subject.current_request_id)
    with subject.request_context("executor-request"):
        assert await asyncio.to_thread(subject.current_request_id) == "executor-request"
        assert await loop.run_in_executor(pool, subject.current_request_id) is None
        context = copy_context()
        copied = await loop.run_in_executor(pool, context.run, subject.current_request_id)
        assert copied == "executor-request"
        assert await loop.run_in_executor(pool, subject.current_request_id) is None
assert subject.current_request_id() is None
```

### B. Build the contract harness

**New layout per module:**

```text
<module>/
  contract/test_contract.py   one suite, run against any subject
  lab/starter.py              what the learner edits
  solution/solution.py        the reference
  mutants/<what_is_wrong>.py  known-wrong submissions, at least one
```

**Projects use the same layout**, with two differences:
- Move `starter/<name>_starter.py` to `lab/starter.py`.
- Add `solution/solution.py`, a thin adapter that exposes the packaged reference under the starter's names. For Project 2 that is `async def ingest(transport, record_ids, **options)`, which calls `Pipeline(transport, **options).run(record_ids)`. The starter's `ingest` needs the same keyword options: `workers`, `capacity`, `attempts`, `timeout`, `retry_delay`.

Keep the projects' own `solution/tests/`; they test the package itself.

Delete `lab/test_lab.py` and `solution/test_solution.py` once their checks live in the contract. In 25 of 27 modules they are the same file to within one line. The `exercise` marker goes away too.

**B1. Root `conftest.py`:**

```python illustrative
# file: conftest.py
"""Run each lab contract against the starter, the reference, or known-wrong code."""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

from tests.helpers import load_module


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--subject", choices=("starter", "solution", "mutants"), default="solution"
    )


def _subjects(module: Path, kind: str) -> list[Path]:
    if kind == "mutants":
        return sorted((module / "mutants").glob("*.py"))
    return [module / ("lab/starter.py" if kind == "starter" else "solution/solution.py")]


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "subject" in metafunc.fixturenames:
        module = Path(metafunc.module.__file__).parents[1]
        paths = _subjects(module, metafunc.config.getoption("--subject"))
        metafunc.parametrize("subject", paths, indirect=True, ids=lambda path: path.stem)


@pytest.fixture
def subject(request: pytest.FixtureRequest) -> ModuleType:
    request.node.user_properties.append(("subject", str(request.param)))
    return load_module(request.param)
```

The default is `solution`, so plain `pytest` still checks the references. Learners run `uv run pytest --subject=starter <module>/contract`.

**B2. `tools/check_labs.py`** enforces the rules:

```python illustrative
# file: tools/check_labs.py
"""Prove that contracts accept references and reject starters and known-wrong code."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ("solution", "starter", "mutants")
Outcomes = dict[str, list[tuple[str, str]]]


def start(kind: str, contracts: list[str], report: Path) -> subprocess.Popen[bytes]:
    command = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"]
    command += [f"--subject={kind}", f"--junitxml={report}", *contracts]
    return subprocess.Popen(command, cwd=ROOT, stdout=subprocess.DEVNULL)


def outcomes(report: Path) -> Outcomes:
    """Map each subject path to its (test name, outcome) pairs."""
    result: Outcomes = defaultdict(list)
    for case in ElementTree.parse(report).iter("testcase"):
        subject = next(
            (p.get("value", "") for p in case.iter("property") if p.get("name") == "subject"),
            "collection",
        )
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            outcome = "failed"
        else:
            outcome = "skipped" if "skipped" in tags else "passed"
        result[subject].append((case.get("name", "?"), outcome))
    return result


def problems(kind: str, found: Outcomes) -> list[str]:
    errors: list[str] = []
    for subject, cases in sorted(found.items()):
        path = Path(subject)
        label = path.relative_to(ROOT).as_posix() if path.is_absolute() else subject
        failed = [name for name, outcome in cases if outcome == "failed"]
        passed = [name for name, outcome in cases if outcome == "passed"]
        if subject == "collection" or (kind == "solution" and failed):
            errors.append(f"{label}: {', '.join(failed) or 'no subject recorded'}")
        if kind == "starter" and passed:
            errors.append(f"{label}: untouched starter already passes {', '.join(passed)}")
        if kind == "mutants" and not failed:
            errors.append(f"{label}: known-wrong code survives the contract")
    return errors


def main() -> int:
    modules = sorted(path.parent for path in ROOT.glob("*/**/contract/test_contract.py"))
    contracts = [path.relative_to(ROOT).as_posix() for path in modules]
    errors = [
        f"{path.parent.relative_to(ROOT).as_posix()}: no mutants"
        for path in modules
        if not list((path.parent / "mutants").glob("*.py"))
    ]
    with tempfile.TemporaryDirectory() as directory:
        reports = {kind: Path(directory) / f"{kind}.xml" for kind in KINDS}
        running = [start(kind, contracts, report) for kind, report in reports.items()]
        for process in running:
            process.wait()
        for kind, report in reports.items():
            errors += problems(kind, outcomes(report))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {len(contracts)} contracts against references, starters and mutants.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

**B3. `pyproject.toml`:** add `pytest-timeout>=2.3` to the `dev` extra and run `uv lock`. Under `[tool.pytest.ini_options]`, set `timeout = 20`, set `asyncio_default_fixture_loop_scope = "function"`, reduce `addopts` to `--import-mode=importlib`, and remove the `exercise` marker.

A timeout is needed because the untouched 4.4 starter currently hangs its test forever.

**B4. `tools/validate.py`:** run `tools/check_labs.py` after typing.

### C. Fix the reference solutions

**C1. 2.2 atomic writer.** It changes the target's permissions from 0644 to 0600 and never syncs to disk.

```python illustrative
# file: curriculum/02-pythonic-design/02-exceptions-context-managers/solution/solution.py
import os
import secrets
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO


@contextmanager
def atomic_writer(path: Path) -> Iterator[IO[str]]:
    """Replace path only after the new content is complete and on disk."""
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            shutil.copymode(path, temporary)
        temporary.replace(path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
```

Tell learners in the lesson that atomic (no half-written file) and durable (survives power loss) are different promises. Full durability also needs the directory synced.

**C2. 4.2 processes.** It sends one integer per task, about 3,900 times slower than serial at `limit=5000`, and it only works with `fork`.

```python illustrative
# file: curriculum/04-concurrency-and-async/02-processes-ipc-and-gil/solution/solution.py
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise


def _square_range(bounds: tuple[int, int]) -> int:
    return sum(value * value for value in range(*bounds))


def square_sum(limit: int) -> int:
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    return _square_range((0, limit))


def process_square_sum(limit: int, workers: int = 2, *, start_method: str = "spawn") -> int:
    """Send one coarse range to each worker; works with every start method."""
    if limit < 0 or workers < 1:
        raise ValueError("limit must be nonnegative and workers positive")
    edges = [limit * index // workers for index in range(workers + 1)]
    context = multiprocessing.get_context(start_method)
    with ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        return sum(pool.map(_square_range, pairwise(edges)))
```

**C3. 4.4 backpressure.** Two bugs: the source was still open on return at all 40 cancellation points tried, and a source that raises `CancelledError` hangs the consumer. The old API also hid backpressure, because collecting into a list never makes the producer wait. So the function changes from `bounded_collect` to `bounded_consume`, with a slow handler.

```python illustrative
# file: curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/solution/solution.py
import asyncio
from collections.abc import AsyncIterable, Awaitable, Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class _Item[T]:
    value: T


@dataclass(frozen=True, slots=True)
class _Failure:
    error: BaseException


class _End:
    pass


class SourceCancelledError(RuntimeError):
    """The source was cancelled by someone other than our caller."""


async def bounded_consume[T](
    source: AsyncIterable[T], handle: Callable[[T], Awaitable[None]], capacity: int
) -> int:
    """Handle every item with at most capacity queued; return the number handled."""
    if capacity < 1:
        raise ValueError("capacity must be positive")
    queue: asyncio.Queue[_Item[T] | _Failure | _End] = asyncio.Queue(maxsize=capacity)

    async def produce() -> None:
        iterator = aiter(source)
        outcome: _Failure | _End = _End()
        try:
            async for item in iterator:
                await queue.put(_Item(item))
        except BaseException as error:
            task = asyncio.current_task()
            if task is not None and task.cancelling():
                raise
            outcome = _Failure(error)
        finally:
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                await aclose()
        await queue.put(outcome)

    producer = asyncio.create_task(produce())
    handled = 0
    try:
        while True:
            message = await queue.get()
            if isinstance(message, _End):
                return handled
            if isinstance(message, _Failure):
                if isinstance(message.error, asyncio.CancelledError):
                    raise SourceCancelledError("source was cancelled") from message.error
                raise message.error
            await handle(message.value)
            handled += 1
    finally:
        producer.cancel()
        await asyncio.gather(producer, return_exceptions=True)
```

The key idea to teach: `task.cancelling()` separates "my caller asked me to stop" from "something I depend on was cancelled".

**C4. Project 2 loses data.** If a transport call raises `CancelledError`, a worker dies quietly. `[1, 2]` returned only record 1, `[1, 2, 3]` raised `KeyError`, and one worker hung. In `pipeline.py`, add `class TransportCancelledError(Exception)`, export it, and add this clause to `_fetch_payload` *before* the existing `except`:

```python illustrative
except asyncio.CancelledError as error:
    task = asyncio.current_task()
    if task is None or task.cancelling():
        raise
    raise TransportCancelledError(f"record {record_id} fetch was cancelled") from error
```

All three cases then raise `PipelineError`.

**C5. Project 1 crashes on invalid UTF-8.** In `streams.py`, open the file as `"rb"`, decode line by line, and turn `UnicodeDecodeError` into `EventDecodeError(line_number, "invalid UTF-8")`. The command then exits with 2 and names the line.

**C6. 5.2 GC.** The old signature can be satisfied by `return 1, True`. Change it to `collect_cycle(make_node)`, returning `(alive_before_collect, alive_after_collect)`. The test supplies the node class, so it can see whether a real cycle was made.

### D. Write contracts that reject wrong code

These wrong submissions passed the old tests. Save each one in `mutants/`. The check on the right was prototyped and rejects it.

| Lab | Wrong submission | Check that rejects it |
|---|---|---|
| 2.1 | Loads all input first | After one `next()` on a counted source, exactly `size` items were taken |
| 2.2 | Writes in place | Inside the `with`, the target still reads `old`; its mode is unchanged afterwards |
| 2.3 | Value stored on the descriptor | Two instances hold different values; an unset field raises `AttributeError` |
| 3.2 | Logs each value, f-strings | Exactly one record, it has `record.args`, and no raw value appears |
| 3.3 | `return function` | `wrapped is not add` and `__wrapped__ is add`, plus the static fixture below |
| 4.1 | No lock | Forced interleaving, below |
| 4.2 | No process started | Count `ProcessPoolExecutor.submit` calls: between 1 and 8, on every start method |
| 4.3 | Returns `[]` | A slow job listed before a fast one still comes back first |
| 4.4 | Serial loop, no queue | With a blocked handler, the source yields `capacity + 1` to `capacity + 2` items |
| 4.5 | Hard-coded values | Patch `sys._is_gil_enabled` and `sysconfig.get_config_var` both ways |
| 5.1 | Hard-coded tuple | Compare with `dis.get_instructions` for a loop and for a lambda |
| 5.2 | `return True, False` | Test-supplied nodes: two made, both alive when `gc.collect` runs, both dead after |
| 5.4 | Never reads a clock | Time a 2 ms sleep; every sample is at least 1.9 ms |
| 5.5 | No native call | Load the module with a recording `ctypes.CDLL`; check `argtypes`, `restype` and call count |
| P1 | No validation | Six bad shapes name the line only; `count_levels` accepts a generator |
| P2 | Serial, no retry | Two fetches overlap; queue bound holds; retry, timeout and inner cancellation all covered |
| P3 | `parse_fast = parse_slow` | Peak memory at 40,000 records is under 3 times the peak at 1,000 |
| P4 | Never closes the source | Early stop closes sync and async sources; each discovery stage is reported |

Three techniques are worth copying exactly.

**Forced interleaving (4.1).** An unlocked counter passed the old test 40 times out of 40 on normal builds. This makes the lost update certain, because the read pauses before the write:

```python illustrative
# file: curriculum/04-concurrency-and-async/01-threading-and-synchronization/contract/test_contract.py
import time
from concurrent.futures import ThreadPoolExecutor
from types import ModuleType


def test_increment_is_atomic_under_forced_interleaving(subject: ModuleType) -> None:
    class Probe(subject.LockedCounter):  # type: ignore[name-defined, misc]
        @property
        def _count(self) -> int:
            value: int = self.__dict__["stored"]
            time.sleep(0.0005)
            return value

        @_count.setter
        def _count(self, value: int) -> None:
            self.__dict__["stored"] = value

    counter = Probe()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: counter.increment(), range(40)))
    assert counter.value == 40
```

**Cancellation sweep (4.4).** Cancel after every possible number of loop turns, not at one convenient moment:

```python illustrative
# file: curriculum/04-concurrency-and-async/04-cancellation-backpressure-context/contract/test_contract.py
import asyncio
from collections.abc import AsyncIterator
from types import ModuleType

import pytest


class Source:
    def __init__(self, limit: int | None = None, error: BaseException | None = None) -> None:
        self.limit, self.error = limit, error
        self.produced, self.closed = 0, False

    async def items(self) -> AsyncIterator[int]:
        try:
            while self.limit is None or self.produced < self.limit:
                self.produced += 1
                yield self.produced
            if self.error is not None:
                raise self.error
        finally:
            self.closed = True


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


async def test_counts_and_order(subject: ModuleType) -> None:
    source, seen = Source(limit=5), []

    async def handle(item: int) -> None:
        seen.append(item)

    assert await subject.bounded_consume(source.items(), handle, 2) == 5
    assert seen == [1, 2, 3, 4, 5]
    assert source.closed


@pytest.mark.parametrize("capacity", [1, 4])
async def test_buffer_fills_then_stops(subject: ModuleType, capacity: int) -> None:
    source, gate = Source(), asyncio.Event()

    async def handle(_: int) -> None:
        await gate.wait()

    task = asyncio.create_task(subject.bounded_consume(source.items(), handle, capacity))
    await turns(50)
    assert not task.done()
    assert capacity + 1 <= source.produced <= capacity + 2
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_cancelling_at_any_turn_closes_the_source(subject: ModuleType) -> None:
    async def handle(_: int) -> None:
        await asyncio.sleep(0)

    for turn in range(1, 40):
        source = Source()
        task = asyncio.create_task(subject.bounded_consume(source.items(), handle, 1))
        await turns(turn)
        assert not task.done()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert source.closed or source.produced == 0, f"leaked at turn {turn}"


async def test_source_failure_is_raised(subject: ModuleType) -> None:
    async def handle(_: int) -> None:
        pass

    with pytest.raises(ValueError, match="injected"):
        async with asyncio.timeout(1):
            await subject.bounded_consume(Source(1, ValueError("injected")).items(), handle, 1)


async def test_cancelled_source_never_hangs(subject: ModuleType) -> None:
    async def handle(_: int) -> None:
        pass

    source = Source(1, asyncio.CancelledError())
    with pytest.raises(subject.SourceCancelledError):
        async with asyncio.timeout(1):
            await subject.bounded_consume(source.items(), handle, 1)
```

**Static pass/fail fixture (3.3).** Run `mypy --strict` on a file that imports the submission. A wrong call that must be rejected carries `# type: ignore[arg-type]`. If the submission wrongly accepts it, strict mode reports an unused ignore and the test fails. Start the test with `pytest.importorskip("mypy")`, because the free-threaded job does not install mypy. Remove the type annotations from the 3.3 starter: they are part of the answer, and with them the static test already passes.

**Mistakes to avoid.** Both came up while prototyping:
- `pytest.raises(Exception)` and `pytest.raises(RuntimeError)` also accept the starter's `NotImplementedError`. Always name the exact exception, or a private test exception.
- 4.2 must import the submission under a real module name. Copy it to `tmp_path` under a unique name, prepend that folder to `sys.path`, and import it. `tests/helpers.py` creates names that child processes cannot find.

**The other 13 labs.** Move the existing test into `contract/`, then add at least one mutant. These suggestions have *not* been run. If one survives, strengthen the contract.

| Lab | Suggested mutant | Contract addition |
|---|---|---|
| 1.1 | Appends to the input and returns it | none expected |
| 1.2 | Treats any two-item list as `get` | `["delete", "x"]` raises `ValueError` |
| 1.3 | State shared through a mutable default | none expected |
| 1.4 | `if value not in result` (quadratic) | Count comparisons with a `str` subclass |
| 2.4 | Calls `key` twice per item | Count `key` calls |
| 2.5 | `Counter.most_common(k)` | none expected |
| 3.1 | Removes inner spaces | `"ad min"` raises `ValueError` |
| 3.4 | Regular expression instead of TOML | An earlier `[tool.demo]` table with its own `name` |
| 5.3 | Copies the bytes | none expected |
| 6.1 | Catches `BaseException` | A plugin raising `KeyboardInterrupt` must propagate |
| 6.2 | Registers before validating | none expected |
| 6.3 | Sets `None` on exit instead of resetting | none expected |
| 6.4 | `stacklevel=1` | none expected |

### E. Remove lab answers from lessons

Replace the example that gives the answer. The new one should teach the same idea on a different problem. Keep it `python verified`.

| Lesson | Gives away | Replace with |
|---|---|---|
| 1.2 | the whole command matcher | mapping and class patterns with a guard |
| 1.3 | `make_counter` | late binding, shown through `__closure__[0].cell_contents` |
| 1.4 | the dedupe loop | a key whose hash changes after insertion, so lookup fails |
| 2.1 | `batched` | when a generator's `finally` runs: exhaustion, `close()`, a consumer error. Mention `itertools.batched` (3.12). |
| 2.3 | the descriptor's storage | data versus non-data descriptor precedence |
| 2.5 | the tie-breaking sort | `heapq.nsmallest`, and `groupby` on unsorted input |
| 3.3 | `trace` | a `Concatenate` decorator that supplies the first argument |
| 4.3 | ordered `run_all` | `TaskGroup` failure handled with `except*` |
| 5.2 | the cycle | refcount-only release seen through a weakref callback |
| 5.5 | the `strlen` wrapper | another libc function with explicit types |
| 6.2 | both registries | `__init_subclass__` with a class keyword argument |

### F. Close the tooling gaps

| # | Where | Change | Proof it works |
|---|---|---|---|
| F1 | `tools/check_packaging.py` | Run each project's tests against the installed wheel, and run the `streamlog` command | Pointing the command at a missing function makes the check fail |
| F2 | `tools/check_typing.py` | Also check starters, experiments, contracts and project tests | A type error in a starter makes it fail |
| F3 | `tools/check_curriculum.py` | Require `contract/`, at least one test and at least one mutant; stop requiring the old test files | Emptying a contract makes it fail |
| F4 | `docs/learning-path.md`, `docs/competency-map.md` | Remove claims about stage diagnostics and unseen assessments until stage 2 builds them | A search for "diagnostic" and "unseen" finds no false claim |
| F5 | `README.md`, `docs/authoring-guide.md`, `CONTRIBUTING.md` | Describe `--subject=starter`, contracts and mutants | The README commands work in a fresh clone |
| F6 | `docs/migration-map.md` | Delete it, and any links to it | No broken links |

For F1, this worked for all three packages:

```bash
uv build --out-dir "$out/dist" projects/01-streaming-cli/solution
cp -r projects/01-streaming-cli/solution/tests "$out/run/tests"
printf '[pytest]\nasyncio_mode = auto\n' > "$out/run/pytest.ini"
cd "$out/run" && uv run --no-project --isolated --with "$out"/dist/*.whl \
  --with pytest --with pytest-asyncio --with hypothesis python -m pytest -q
```

For F2, expect a small clean-up. Before any changes, strict mypy found 3 errors in experiments, 10 in lab tests, 6 in project tests and none in lab starters.

### G. CI

```yaml
# file: .github/workflows/ci.yml
name: curriculum-ci

on:
  push:
  pull_request:

jobs:
  validate:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.12", "3.13", "3.14", "3.15"]
    env:
      UV_PYTHON: ${{ matrix.python-version }}
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv sync --extra dev
      - run: uv run --no-sync python tools/validate.py

  free-threaded:
    runs-on: ubuntu-latest
    env:
      UV_PYTHON: 3.14t
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv sync --extra dev --no-install-package mypy
      - run: uv run --no-sync python -c "import sys; assert not sys._is_gil_enabled()"
      - run: uv run --no-sync python -m pytest -q
```

- `UV_PYTHON` matters: without it, `uv sync` follows `.python-version` and builds a 3.15 environment on every leg.
- The last CI run warned that these action versions use a deprecated Node.js. Look up the current major versions and update both.

## 5. Exit checks

Stage 1 is done only when all of these hold:

1. `uv run python tools/validate.py` passes on 3.12, 3.13, 3.14 and 3.15, and `pytest` passes on 3.14t.
2. `tools/check_labs.py` covers 27 modules and 4 projects: references pass, starters fail everything, no mutant survives.
3. No starter takes longer than the timeout.
4. Each F-row proof was tried in a scratch clone and failed as described.
5. In a fresh clone, the README commands work with no extra flags.
6. If the user agreed to push, GitHub CI is green, including the free-threaded job.

## 6. If you must stop early

A, B and C are each safe to stop after. During D, finish the module you are on, because a module with a contract but no mutants fails `check_labs.py`. Fill in the record below either way.

## 7. Handoff record (fill in before ending the session)

- **Status:** done locally on 25 December 2026. One exit check is open: GitHub CI has not run, because the user chose not to push yet (exit check 6).
- **Commit or branch at the end:** branch `stage-1-honest-checks`. Commit `21c9513` holds the user's nine earlier edits. All stage 1 work is uncommitted in the working tree, for the user to review.
- **Finished items (A1–G):** all of A1–A9, B1–B4, C1–C6, D (27 modules and 4 projects, 60 mutants), E (11 lessons), F1–F6 and G.
- **Unfinished items, and why:** none. The new `ci.yml` parses and its commands were run locally, but not on GitHub.
- **Exit checks, with the actual output of each:**
  1. `tools/validate.py` ended with "All curriculum validation passed." on 3.12.16, 3.13.18, 3.14.11 and 3.15.3. On 3.14.11t: "245 passed, 1 skipped" (the skip is 3.3's mypy test; that job does not install mypy).
  2. "Checked 31 contracts against references, starters and mutants."
  3. The whole starter run takes about 3 seconds; no test comes near the 20-second timeout.
  4. In throwaway copies, all of these failed as they should: a missing `streamlog` entry point, a package left out of the wheel, a type error in a starter, an empty contract, a module without mutants, an empty lesson, a wrong reference, a solved starter, a correct "mutant", and a contract that cannot be imported. No broken links (79 links and 61 paths checked).
  5. In a fresh clone with the changes on top, every README command worked, including full validation.
  6. Open, see Status.
- **Suggested mutants that survived, and what you changed:** none survived once the contract additions from section 4D were in place. Each mutant was checked to fail for its intended reason, not because of a crash. Reliability: the timing-sensitive contracts passed 36 of 36 repeated runs, and the lock mutants of 4.1 were rejected in 36 of 36.
- **Project 3 numbers on 3.15.3, and whether its conclusion changed:** the conclusion did not change. Peak memory fell from 723,597 to 4,822 bytes (ratio 150.06) in all nine runs. Speed is a tie: the median ratio was 1.028 with 25 samples, and it ranged from 0.791 to 1.111 over six runs with the default 5 samples. The report therefore uses `--repeats 25`.
- **Changes from this plan, and why:**
  - C3: the listing above hangs forever if the source's `aclose()` raises, or if the source is not iterable. The solution now treats both as failures, and `test_failing_cleanup_never_hangs` covers it. The test sources are finite, so that an unbounded queue fails a test instead of filling memory.
  - C6: the solution also switches automatic collection off while it looks, and restores the setting.
  - B1: `pythonpath` also contains `"."`, so that plain `uv run pytest` can import `tests.helpers`.
  - B2: `check_labs.py` looks only in `curriculum/` and `projects/` (the listing also walked `.venv`), and it reports a subject for which no test ran and a contract that cannot be imported.
  - F1: packages are built from a clean copy, because an old `build/` folder can leak removed files into a wheel. The test tools have the locked versions.
  - F2: all files are checked in one mypy process, through uniquely named copies. The 3.3 starter is excluded, because writing its annotations is the exercise.
  - F3: projects are checked like modules, and an empty lesson now fails.
  - E: the experiments of 1.4, 3.3, 5.2, 5.5 and 6.2, and the 5.1 lesson, also contained their lab's answer. They were replaced too.
  - Project 4: `Plugin.name` is now a read-only property. The package's own frozen built-in plugins did not satisfy the old protocol under strict typing.
  - Project 3: its starter now contains the strict baseline and `ParseError`, so the contract can compare errors.
  - F4: four mastery gates in stage 6 promised "unseen" material that does not exist. They were reworded.
  - G: `setup-uv` is pinned to `v10.4.2`, because it publishes no major-version tags after `v7`.
- **Decisions the user made:** commit the nine earlier edits separately, on a new branch; leave the stage 1 work uncommitted; do not push.
- **Anything stage 2 must know:**
  - Starters state their whole contract in the docstring. Keep that rule: a learner should not have to read a test to discover a requirement.
  - `check_labs.py` expects untouched starters, so it fails in a clone where someone has solved a lab. The README says so. Stage 2 may want a separate place for learners' work.
  - Tests that patch the standard library do it in a fixture listed before `subject`, so that the patch is active when the submission is imported.
  - The repo is on a slow Windows mount. Full validation takes one to three minutes there, and about 25 seconds from a copy on the Linux file system.
