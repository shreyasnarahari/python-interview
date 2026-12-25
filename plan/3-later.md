# Stage 3 (Later): reach expert level

**Start a new session with:** "Read `plan/3-later.md` and carry it out, starting with the next unfinished part."
**Previous stage:** `plan/2-next.md`.

## 1. Goal

After this stage, a learner who finishes the course can read CPython source to answer a question, defend a performance decision with data, and evolve a published package without breaking its users.

**In scope:** the CPython units, the evolving package, imports and API evolution, native code, subinterpreters, expert assessment.
**Out of scope:** new topics outside this list. Finish depth before adding breadth.

This is split into parts A to E. **Plan on at least one session per part.** A and B are independent. C needs stage 2's packaging unit. D and E come last.

## 2. Entry checks

1. Read the handoff record at the end of `plan/2-next.md`. If its status is not "done", stop and tell the user what is missing.
2. Read the handoff record at the end of this file to find the next unfinished part.
3. Run `uv run python tools/validate.py` and `uv run python tools/learn.py status`. Both must work.
4. Check which Python versions are current. If one newer than 3.15 has been released, add it to CI first and let `check_claims.py` list what needs review.

## 3. What you need to know

After stage 2, units live in `course/<stage>/<unit>/` with `lesson.md`, `claims.toml`, `predict.toml`, `build/`, `diagnose/` and `gate/`. References live in `solutions/`. Every contract must reject the known-wrong code in `mutants/`. Section 4 of `plan/2-next.md` defines the format and the lesson standard.

Still in their old form: `course/5-cpython/*` (old 5.1–5.5), `course/6-systems/*` (old 6.1 and 6.4), the four projects, and the interview design reviews.

### Decisions already made

- Five old CPython modules become three deeper units.
- Projects 1, 2 and 4 become one evolving package. Project 3 becomes an investigation of that package.
- CPython source links always point to a release tag, never to `main`.
- Performance conclusions need raw data. No speed thresholds in tests.

### Decisions the user must make

Ask at the start of the part that needs the answer:
- **Part C:** the package name, and whether it stays in this repo (recommended) or moves to its own.
- **Part D:** C only (recommended, since `gcc` is already installed), or also Rust with PyO3.
- **Part E:** whether CI should also cover macOS and Windows. Neither has ever been tested.

### Working rules

- Do not commit, push or publish unless the user asks. Never upload to PyPI.
- Finish one unit or release before starting the next.
- Run independent checks in parallel. Keep checks under a minute, except benchmarks that need longer to be reliable.
- Label every measurement with interpreter, build, platform and date.

## 4. Part A: CPython units

### A1. `execution-and-source`

- **Learner can:** trace a line of Python to the C code that runs it, for a named version.
- **Lesson:** source to tokens to AST to code object to frame; specialization; how to find an opcode's implementation.
- **Build:** a tracer using `sys.monitoring` (3.12 and later) that counts calls and lines with little overhead.
- **Diagnose:** a traceback that keeps a large object alive through a frame.
- **Gate:** answer three questions about a tagged release, each with a source link, a function name and a probe that supports the answer. Example: "why does this descriptor win over the instance dictionary?"

Observed on 3.15.3: after 1,000 calls, `a + b` on integers shows `RESUME_CHECK`, `LOAD_FAST_BORROW_LOAD_FAST_BORROW`, `BINARY_OP_ADD_INT`, `RETURN_VALUE` with `dis.get_instructions(f, adaptive=True)`.

**Reading map.** These paths were confirmed to exist at tag `v3.15.3`:

| Question | Where to read |
|---|---|
| What does an opcode do? | `Python/bytecodes.c`, `Python/specialize.c`, `InternalDocs/interpreter.md` |
| How do frames work? | `InternalDocs/frames.md`, `Python/ceval.c` |
| Instance attribute lookup | `Objects/object.c`, `_PyObject_GenericGetAttrWithDict` (line 1893) |
| Class attribute lookup | `Objects/typeobject.c`, `_Py_type_getattro_impl` (line 6694) |
| Dictionaries and lists | `Objects/dictobject.c`, `Objects/listobject.c` |
| Garbage collection | `Python/gc.c`, `Python/gc_free_threading.c`, `InternalDocs/garbage_collector.md` |
| The GIL | `Python/ceval_gil.c` |
| Task groups | `Lib/asyncio/taskgroups.py`, `Modules/_asynciomodule.c` |

Have learners compare the C lookup with the Python `lookup` they wrote in stage 2.

**Source references in claims.** Add optional `tag`, `path` and `symbol` fields to `claims.toml`. A scheduled CI job downloads the tagged file and checks that the symbol is there. Keep it out of the pull-request job, because it needs the network.

### A2. `memory-and-gc`

- **Learner can:** explain why memory is still in use, and which mechanism would free it.
- **Merges:** old 5.2 and 5.3.
- **Build:** a packet parser that uses `memoryview` without copying, and releases its views.
- **Diagnose:** two leaks: a cycle with a long-lived cache, and a `bytearray` that cannot resize because a view is still open.
- **Gate:** given a growing process, find the cause with `tracemalloc` and `gc`, fix it, and show before and after data.

**Centrepiece experiment.** The machine has both collectors: `/usr/bin/python3` is 3.14.4 (incremental), and uv's 3.14 is 3.14.11 (generational).

```python illustrative
# file: course/5-cpython/memory-and-gc/experiments/collector_peak.py
"""Compare peak memory for cyclic garbage. Run once per interpreter."""

import gc
import resource
import sys


class Node:
    __slots__ = ("me", "pad")
    me: "Node"
    pad: bytearray


def churn(count: int) -> None:
    for _ in range(count):
        node = Node()
        node.me = node
        node.pad = bytearray(2000)


def main() -> None:
    keep = [[index] for index in range(300_000)]
    churn(400_000)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
    print(sys.version.split()[0], gc.get_threshold(), f"peak {peak} MB", len(keep))


if __name__ == "__main__":
    main()
```

Measured on 24 December 2026. Repeated runs of the same build agreed to within 1 MB:

| Python | Collector | Peak memory |
|---|---|---|
| 3.14.4 (Ubuntu, GCC) | incremental | about 460 MB |
| 3.14.11 (uv, Clang) | generational | about 50 MB |
| 3.15.3 (uv, Clang) | generational | about 50 MB |

The builds also differ in compiler and packaging, so learners must say why the collector is the likely cause and how they would rule out the rest. For example, install uv's 3.14.4 in a scratch folder. The Ubuntu package may also be updated, so check its version first.

### A3. `performance-investigation`

- **Learner can:** find the real bottleneck, and reject plausible wrong ones with data.
- **Merges:** old 5.4 and Project 3.
- **Build:** a benchmark runner with interleaved samples, a warm-up, result checks and recorded metadata. Then compare it with `pyperf`.
- **Diagnose:** a benchmark that gives the wrong answer: results never checked, one variant always timed first, or setup included in the timing.
- **Gate:** a slow program with five believable causes, of which one dominates. The learner profiles first, then submits a report.

**The report is data, not only prose.** `tools/check_report.py` requires:
- environment details and raw samples for each variant;
- a profile captured before any change;
- at least two *rejected* hypotheses, each with its own measurements;
- a decision that matches the data, including "no change" when that is right.

**Profilers.** Teach `profiling.sampling` on 3.15 (subcommands `run`, `attach`, `dump`, `replay`), and `cProfile` everywhere. The `profile` module is deprecated in 3.15 and due for removal in 3.17.

**JIT.** In uv's 3.15.3, `sys._jit.is_available()` is true and `is_enabled()` is false. Make it an optional investigation, not a claim that it is faster.

## 5. Part B: imports and API evolution

### B1. `imports-and-plugins`

- **Learner can:** explain what `import x` does, and extend it only when nothing simpler works.
- **Build:** a `sys.meta_path` finder that loads plugins from a bundle, with correct `__spec__` and tracebacks.
- **Diagnose:** a circular import, a module loaded twice under two names, and a local file that hides a standard module.
- **Gate:** cut the start-up time of a command. Show evidence from `-X importtime`, and keep import errors visible.
- **Also teach:** entry points; `lazy import` (3.15; confirmed that the module is not loaded until first use) and `importlib.util.LazyLoader` for older versions.
- **Mutants:** changes `sys.path`; leaves a half-loaded module in `sys.modules`; hides `ImportError`; catches `BaseException`.

### B2. `api-evolution`

- **Learner can:** change a public API without surprising its users.
- **Starts from:** old 6.4, one of the better old modules.
- **Build:** a deprecation helper that uses `warnings.deprecated` on 3.13 and later, and works on 3.12.
- **Diagnose:** a "harmless" change that breaks callers: a renamed keyword, a narrower type, a new exception.
- **Gate:** given two versions of a package, classify each change as compatible or breaking, and prove each breaking one with a failing client test.

## 6. Part C: one evolving package

Replace Projects 1, 2 and 4 with one package in `system/`. Each release starts from the last one, so learners change code they already shipped.

| Release | New work | Reuses | Proof |
|---|---|---|---|
| 1.0 | Streaming CLI and library, typed, installable | Project 1 | Contract and command run against the wheel |
| 1.1 | Async pipeline with bounded workers | Project 2 | Cancellation sweep and load test |
| 1.2 | Plugins through entry points | Project 4 | A **second** package installs a plugin into it |
| 1.3 | A measured performance change, or a measured decision not to | Project 3 | `check_report.py` accepts the report |
| 2.0 | Remove a deprecated API, support a new Python | B2 | Old client tests pass on 1.3; the documented breaks are the only failures on 2.0 |

Rules:
- Keep a `client_tests/` suite per release. Run every older suite against every newer wheel.
- Each release has a brief, a starter (the previous reference), a contract and mutants.
- Start from the existing references as fixed in stage 1. Remove the test-only methods `wait_until_full` and `wait_for_retry` from the public API; tests should watch a fake transport instead.
- Delete the old project folders only when every contract they had exists in `system/`.

**Mutants worth having:** entry point declared but never loaded; plugin order depends on install order; a failing plugin takes down the others; cancellation loses a record; `py.typed` missing from the wheel; 2.0 breaks something it did not announce.

## 7. Part D: native code and interpreters

### D1. `native-boundaries`

- **Learner can:** decide whether native code is justified, and own memory correctly across the boundary.
- **Replaces:** old 5.5, whose lab was a `strlen` wrapper.
- **Build:** a C extension that processes a buffer without copying and releases the GIL for the long part.
- **Diagnose:** a reference leak and a missing error check, found with a debug build or repeated-call memory tests.
- **Gate:** the same function in Python, `ctypes` and C. Measure cost per call and per byte, and recommend one, including the packaging cost.
- **Packaging:** the stable ABI (`abi3`), and `abi3t` for free-threaded 3.15. Build wheels with `cibuildwheel`. Show what happens when an extension does not declare free-threading support.

`gcc` 14.3 is installed locally. Read the current C API documentation for each version before writing code: this area changes in every release.

### D2. `subinterpreters`

- **Learner can:** choose between threads, processes and interpreters for a workload.
- **Versions:** `concurrent.interpreters` and `InterpreterPoolExecutor` need 3.14. Both were confirmed to work on 3.14.11 and 3.15.3.
- **Build:** run one CPU-bound job four ways: threads on a normal build, threads on 3.14t, processes, interpreters.
- **Gate:** a decision record with data, limits on shared objects, and one workload where each option wins, or an honest statement that it never did.

## 8. Part E: expert assessment and finish

1. **Reference reviews** for DR1–DR3 and CI1–CI4. Each gives two acceptable designs with their costs, and one tempting design with its flaw. Keep them in `solutions/`.
2. **Runnable prototypes** for CI1–CI4, with contracts and mutants. Check first whether stage 2 already used CI2 and CI3 as gates; if so, change the constraints.
3. **Timed scenarios** in `assessment/`: unfamiliar broken code with a symptom, a time limit and an automatic check. At least two for each stage.
4. **Final defence.** The learner receives a change request against `system/` 2.0, ships it, and answers the project rubric in writing. The checkable parts run in code: tests, typing, wheel, client suites. The rest gets a review guide.
5. **Python 3.15 free-threaded CI.** Add 3.15t once `hypothesis` ships a wheel for it.
6. **Documentation pass.** Rewrite the README, learning path and competency map from what exists. Every promise must name the check behind it.
7. **Wrong-answer audit.** For every contract, someone who did not write it tries three new wrong submissions. Any that pass become mutants.

## 9. Exit checks

1. `validate.py` passes on every supported version, and the test suite passes on free-threaded CI.
2. Every unit meets the lesson standard and has working contracts, mutants and a gate.
3. Every CPython claim has a passing probe. Claims about implementation also have a tagged source reference that the scheduled job confirms.
4. `system/` has five releases, and the client-test matrix matches the documented breaks exactly.
5. The performance and native gates reject a report with missing raw data or fewer than two measured rejections.
6. The wrong-answer audit is finished, and its results are recorded below.
7. A fresh clone works using only the README.
8. The `plan/` folder can be deleted, once the user agrees.

## 10. If you must stop early

Stop between units or releases. The repo must pass `validate.py`. Update the table and the record below.

| Part | Status | Finished | Notes |
|---|---|---|---|
| A CPython units | done | 25 December 2026 | 3 units; `check_sources.py` with a scheduled job; `check_report.py` |
| B imports and API evolution | done | 25 December 2026 | 2 units |
| C evolving package | done | 25 December 2026 | `streamforge`, 5 releases in `system/`; the old projects are gone |
| D native code and interpreters | done | 25 December 2026 | 2 units; C only |
| E assessment and finish | done | 25 December 2026 | reviews, 4 prototypes, 12 timed tasks, final defence, 3.15t in CI, documents, audit |

## 11. Handoff record (update at the end of every session)

- **Status:** done locally on 25 December 2026. All parts A to E are finished. The first CI run on GitHub, for `ba9d29e`, passed 3 of 6 jobs; see the end of this record.
- **Commit or branch at the end:** all three stages are a single commit on `main`, on top of `21c9513`, as the user asked. `.git/stage-1-uncommitted.patch` and `.git/stage-2-uncommitted.patch` still hold the state at the end of stages 1 and 2, in the local clone only.
- **Next unfinished item:** none in this plan. What is left is for people: let somebody who has not written the contracts try to fool them.
- **Python versions used, exactly:** CPython 3.12.16, 3.13.18, 3.14.11, 3.15.3, and free-threaded 3.14.11 and 3.15.3, all built by uv. For the collector experiment also Ubuntu's 3.14.4 and uv's 3.14.4.
- **Exit checks, with actual output:**
  1. "All curriculum validation passed." on 3.12.16, 3.13.18, 3.14.11 and 3.15.3. On free-threaded 3.14.11 and 3.15.3: "1206 passed, 15 skipped", and "Checked 15 contracts against references, starters and mutants." for the concurrency units. The skipped tests need `mypy` or a GIL.
  2. "Checked 24 units and 5 releases." All 97 contracts reject their mutants, 725 in total: "Checked 97 contracts against references, starters and mutants." The 7 new lessons have 1,090 to 1,466 words without code. That they cover every edge case was checked by reading only, and by their author.
  3. "Checked 77 claims" on all six builds. All 32 claims about the implementation have a tagged place in the source, which `check_claims.py` now requires. "Checked 40 references to the source of CPython." The scheduled job itself has not run yet.
  4. `check_system.py`: 20 runs of client suites and own tests. The only failures are the two that `system/2.0/contract/breaks.toml` announces: "Only what was announced is broken."
  5. The performance gate has the mutants `medians_instead_of_samples` and `rejects_only_one`, the native gate `medians_instead_of_samples` and `compares_with_the_slow_version_only`. All are rejected.
  6. Finished as far as one author can do it; see below.
  7. In a clone of a throwaway commit, every command of the README worked, including a complete path through one unit, a unit with C code, two releases and a timed task. `git status` stayed empty, and `validate.py` ended with "All curriculum validation passed."
  8. The folder `plan/` can be deleted once the user agrees. Nobody has been asked yet.
- **Measurements that differ from this plan:**
  - The collector experiment: 462 MB on Ubuntu's 3.14.4 and 50 MB on 3.14.11, as in the plan. The control that the plan suggests, uv's own 3.14.4, needed 468 MB, so neither compiler nor packaging is the reason. New: free-threaded 3.14.11 needs 374 MB, because its collector has no generations.
  - `-X importtime` has no line for modules that are loaded with `importlib.import_module()`, on any version. This matters for the evidence in the import gate.
  - Small integers exist once up to 1024 on 3.15, not 256. Tests for lost references need larger numbers.
  - Threads can share the iterator of a `range` on free-threaded 3.15. On 3.14t they get numbers twice. With a list, both do. Of 77 claims, this was the only one with a surprise on 3.15t.
  - `streamforge` 1.3: calling the JSON decoder directly saved 33 % (23 % and 26 % in earlier runs). Three other ideas stayed below the limit of 15 % that was set before, and one was slower.
  - Masking bytes: the best pure Python version saved 81 % of the program, `ctypes` was 17 % slower than that, and a C extension 23 % faster. The reference recommends Python, because of the nine wheels.
  - Threads, processes and interpreters on a normal build: threads win at waiting, a plain loop for tiny jobs, interpreters for one large table. Processes never won clearly.
- **Changes from this plan, and why:**
  - A3: Project 3 was removed together with the other projects in part C, because release 1.3 has taken over its contract.
  - The gate of A1 does not ask the example question of the plan literally, and the reading map in the lesson names files but not the functions that the gate asks for. Otherwise the lesson would contain the answers.
  - C: a mutant of a release has only the files in which it differs. The starter of each release is the reference of the one before; `learn.py ship` begins with the learner's own version if that has passed.
  - C: the change that 2.0 needs for new versions of Python is real: `asyncio.iscoroutinefunction` is deprecated since 3.14.
  - D2 has no diagnose task. The plan has none, and the format allows it.
  - E3: a new command, `learn.py practice`, runs timed tasks and scenarios.
  - E5: `hypothesis` 6.179.0 appeared on 25 December 2026 with wheels for 3.15t. The lock file uses it, and CI tests 3.15t.
  - E7: see below. The plan wants somebody who has not written the contracts. This session had nobody else, so `tools/audit_contracts.py` tries random changes instead.
  - The old form of modules is gone, with all code for it in `tools/`.
- **Repaired on the way, from earlier stages:**
  - The packaging gate changed installed files in place. With uv's default of hard links, that wrote into the user's cache of uv, and later installations got the damaged files. Installs for contracts copy now, and a test guards it.
  - `tests/concurrency.py` gave a second thread 10 ms, which is not enough on a busy machine. One contract failed in 3 of 10 runs under full load, and in 0 of 20 after the repair.
  - A few examples and one claim depended on time in the same way.
- **Decisions the user made:** (25 December 2026) Part C: the package is called `streamforge` and stays in this repo. Part D: C only, no Rust. Part E: CI covers Linux only, and the README says so.
- **Wrong-answer audit results:**
  Nobody but the author of the contracts was there, so a program made the wrong answers: `tools/audit_contracts.py` changes one small thing in a reference, at a random place. Each finding was then read by the author.
  - Round 1 (seed 1): 595 changes in all 97 contracts, 57 accepted. 17 were real holes: `iteration`, `equality-and-hashing`, `attribute-lookup`, `descriptors`, `class-creation` (two), `processes`, `threads-and-races`, `cancellation-under-load`, `memory-and-gc` (two), the diagnostic of stage 2, `streamforge` 1.0 and 1.2, and three timed tasks. Most were boundaries, such as a size of exactly 1.
  - Round 2 (seed 2), after the repairs: 474 changes, 48 accepted, 6 real holes. Five of them were in the client suites of `streamforge`, which were too thin: a later release could have lost `--version` or the list of plugins.
  - Every hole got a test, and nearly all of them a mutant. The other findings change nothing that a user could notice: default values, sizes of samples and buffers, branches for other versions, indentation.
  - Still open: the plan asks for three wrong answers from somebody who has not written the contract. A program finds small slips. It does not misunderstand a task, as people do.
- **Anything a next stage must know:**
  - A full validation needs three minutes on 8 cores if nothing else runs, and 14 minutes of CPU time. The runners of GitHub need 2 to 3.5 minutes for a job.
  - `cibuildwheel` is explained in the lesson about native code, but was not run.
  - The reviewed parts of the final defence need a person. `assessment/defence/review-guide.md` is for them, and nobody has tried it yet.
  - The lessons were checked by code for their form, and by their author for the rest.
  - What the first CI run found, all three in the conditions and not in the course. (1) The job for 3.14 used the runner's own Python 3.14, which still has the incremental collector, and two claims noticed it. CI takes only uv's builds now. (2) Since 3.14, how deeply JSON can be nested depends on the size of the stack. The runners have 16 MB, so a test with 100,000 levels did not reach the limit. It uses a million now. (3) On 3.14t, a memory test had too small a margin.
