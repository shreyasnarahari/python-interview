# Stage 2 (Next): build real practice

**Start a new session with:** "Read `plan/2-next.md` and carry it out, starting with the next unfinished part."
**Previous stage:** `plan/1-now.md`. **Next stage:** `plan/3-later.md`.

## 1. Goal

After this stage, the repo trains and checks skill in the areas where it is weakest: concurrency, the object model, typing and packaging. Learners predict, build, diagnose and extend, and code checks all four.

**In scope:** a new unit format, executable mastery gates, a claims file with version probes, 17 units, stage diagnostics.
**Out of scope:** CPython source reading, performance investigations, the evolving package, native code. Those are stage 3.

This is too much for one session. It is split into parts A to E, and each part ends in a working repo. **Plan on at least one session per part.**

## 2. Entry checks

1. Read the handoff record at the end of `plan/1-now.md`. If its status is not "done", stop and tell the user what is missing.
2. Read the handoff record at the end of this file to find the next unfinished part.
3. Run these, and expect both to pass:

```bash
uv run python tools/check_labs.py     # references pass, starters fail, no mutant survives
uv run python tools/validate.py
```

If stage 1 changed a name or a path used below, follow the repo, not this plan.

## 3. What you need to know

The repo is a Python course. After stage 1, each of the 27 modules has:

```text
contract/test_contract.py   one test suite, run with --subject=starter, solution or mutants
lab/starter.py              what the learner edits
solution/solution.py        the reference
mutants/*.py                known-wrong submissions that the contract must reject
```

What stage 1 did not fix:

- Lessons are summaries. The median was 157 words, code included.
- Difficulty was flat through the old stage 5: the median reference solution was 12 lines.
- Every module README describes a mastery gate, but no code checks one.
- Version claims are prose. Nothing re-tests them when a new Python arrives.
- The answer to 3.3's gate is printed in `interview/debugging/diagnoses.md` (D4).

### Decisions already made

- Rebuild the units below from scratch. Reuse old text only where it is still right.
- 3.12 is the minimum. Newer features are labelled and have a 3.12 path.
- A unit merges only when its contract rejects its mutants, its gate runs and its claims pass on every CI version.
- The repo is public, so gates rely on honesty. Solutions live in a separate tree that lessons never link to.

### Working rules

- Do not commit or push unless the user asks.
- Finish one unit before starting the next. Never leave a unit half-moved.
- Run independent checks in parallel, and keep each check under a minute.
- Python fences in Markdown must say `python verified` or `python illustrative`.

## 4. Part A: foundations

Do this first; every later part depends on it.

### A1. Move to the new layout

One mechanical move with `git mv`, no content changes. `check_labs.py` must pass straight after it.

| New location | Comes from |
|---|---|
| `course/1-semantics/names-and-calls` | 1.1 and 1.3 |
| `course/1-semantics/equality-and-hashing` | 1.4, plus `Counter` and `heapq` from 2.5 |
| `course/1-semantics/iteration` | 2.1, plus `itertools` from 2.5 |
| `course/1-semantics/errors-and-resources` | 2.2 |
| `course/2-object-model/attribute-lookup` | new, first half of 2.3 |
| `course/2-object-model/descriptors` | second half of 2.3 |
| `course/2-object-model/operators-and-containers` | new, plus pattern matching from 1.2 |
| `course/2-object-model/class-creation` | 6.2 |
| `course/3-engineering/testing-and-debugging` | 3.1 |
| `course/3-engineering/typing` | 2.4 and 3.3 |
| `course/3-engineering/packaging` | 3.4 |
| `course/3-engineering/observability` | 3.2, plus diagnostics from 6.3 |
| `course/4-concurrency/threads-and-races` | 4.1 |
| `course/4-concurrency/processes` | 4.2 |
| `course/4-concurrency/asyncio-lifetimes` | 4.3 |
| `course/4-concurrency/cancellation-under-load` | 4.4, plus context from 6.3 |
| `course/4-concurrency/free-threading` | 4.5 |
| `course/5-cpython/*`, `course/6-systems/*` | 5.1–5.5, 6.1, 6.4 moved as they are; stage 3 rebuilds them |

Where two old modules feed one unit, keep both labs under `build/` until the unit is rebuilt. Update `tools/`, `docs/learning-path.md`, the README and interview links in the same change.

### A2. The unit format

```text
course/<stage>/<unit>/
  lesson.md        see the lesson standard below
  claims.toml      every version-specific or CPython claim in the lesson
  predict.toml     questions answered before running code
  build/           starter.py, contract/, mutants/
  diagnose/        broken code with a symptom, contract/, mutants/
  gate/            brief.md, starter.py, contract/, mutants/
solutions/<stage>/<unit>/{build,diagnose,gate}.py
```

Leave out a folder the unit does not need. Do not add files just to match the template.

**Lesson standard.** A reviewer should be able to tick all of these:
1. States the mental model in plain words, then shows where it stops being true.
2. At least three worked examples, one of which fails, with the failure explained.
3. Covers every edge case that the unit's contracts test, without showing the lab answer.
4. Says when *not* to use the technique, and what to use instead.
5. Marks each claim as language, library, CPython or ecosystem, and cites claim IDs.

### A3. Claims with probes

```toml
[[claim]]
id = "cpython.bytecode.return-local"
statement = "Returning a local emits a borrowed load from 3.14."
category = "cpython"      # language, stdlib, cpython, ecosystem or historical
source = "https://docs.python.org/3/library/dis.html"
probe = "[i.opname for i in dis.get_instructions(lambda x: x)][1]"
imports = ["dis"]

[claim.expect]
"3.12" = "LOAD_FAST"
"3.13" = "LOAD_FAST"
"3.14" = "LOAD_FAST_BORROW"
"3.15" = "LOAD_FAST_BORROW"
"3.14t" = "LOAD_FAST_BORROW"
```

`tools/check_claims.py` runs every probe on the current interpreter and compares the result. It must fail when:
- a result differs from `expect`;
- the current version has no entry, so adding a Python version forces a review;
- a lesson cites an unknown ID (`[claim:…]`), or a claim is never cited.

**Seed values.** All of these were observed on 24 December 2026:

| Fact | 3.12.16 | 3.13.18 | 3.14.11 | 3.15.3 | 3.14.8t |
|---|---|---|---|---|---|
| Opcode for `return x` | `LOAD_FAST` | `LOAD_FAST` | `LOAD_FAST_BORROW` | `LOAD_FAST_BORROW` | `LOAD_FAST_BORROW` |
| Opcode for `y = x` | `LOAD_FAST` | `LOAD_FAST` | `LOAD_FAST` | `LOAD_FAST` | `LOAD_FAST` |
| `gc.get_threshold()` | `(700, 10, 10)` | `(2000, 10, 10)` | `(2000, 10, 10)` | `(2000, 10, 10)` | `(2000, 10, 10)` |
| Default start method (Linux) | `fork` | `fork` | `forkserver` | `forkserver` | `forkserver` |
| `sys.flags.thread_inherit_context` | absent | absent | 0 | 0 | 1 |
| `asyncio.Queue.shutdown` | no | yes | yes | yes | yes |
| `warnings.deprecated`, `copy.replace`, `typing.TypeIs` | no | yes | yes | yes | yes |
| `annotationlib`, `InterpreterPoolExecutor` | no | no | yes | yes | yes |
| `frozendict`, `profiling` package | no | no | no | yes | no |
| `itertools.batched` | yes | yes, with `strict` | yes | yes | yes |

3.14.4 reports `(2000, 10, 0)` because it still has the incremental collector.

### A4. Prediction questions

```toml
[[question]]
id = "late-binding"
code = """
fs = [lambda: i for i in range(3)]
print([f() for f in fs])
"""
answer = "[2, 2, 2]"
explain = "All three functions read the same cell, after the loop has finished."
```

The checker runs each `code` on every CI version and compares the output with `answer`. A question may give per-version answers, as claims do.

### A5. The learner command: `tools/learn.py`

| Command | What it does |
|---|---|
| `learn predict <unit>` | Shows the code, records the learner's answer, *then* runs it and explains |
| `learn check <unit>` | Runs the build and diagnose contracts on the learner's files |
| `learn gate <unit>` | Refuses until predictions and checks are done, then runs the gate contract |
| `learn status` | Shows progress for each unit and stage |

Store progress in `.learn/progress.json` and ignore it in Git. Test the command itself: a wrong prediction must be recorded as wrong, and a gate must refuse to run early.

**Part A is done when** one pilot unit (`asyncio-lifetimes`) works end to end with all four commands. Use it to correct the format before writing more units.

## 5. Part B: concurrency

Highest priority. All five of these labs originally accepted wrong answers.

### B1. `threads-and-races`

- **Learner can:** find the invariant a lock protects, force a race on purpose, and avoid deadlock by design.
- **Build:** a bounded cache with `get_or_compute(key, compute)`. Each key is computed once, different keys do not block each other, and a failed compute can be retried.
- **Diagnose:** two transfers that take locks in opposite orders. Reproduce the deadlock with a barrier and read the stacks from `faulthandler`.
- **Gate:** an atomic rule-set swap under concurrent readers, taken from interview scenario CI2.
- **Mutants:** holds the lock while computing; computes a key twice; leaves a failed key stuck; evicts without the lock.
- **Reuse:** the forced-interleaving `Probe` from stage 1's 4.1 contract.

### B2. `processes`

- **Learner can:** choose task size and start method, and handle worker failure.
- **Build:** `parallel_reduce(chunks, function, combine)` that works with every start method and reports which chunk failed.
- **Diagnose:** a pool that hangs or fails only under `spawn`, because its worker is not importable.
- **Gate:** find the task size at which processes beat serial for a given workload. Submit raw samples and the conclusion. No fixed speed threshold.
- **Mutants:** one task per item; lambda worker; `fork` only; shared memory never unlinked; a worker exception that loses its chunk.
- **Known numbers:** one item per task was about 3,900 times slower than serial at 5,000 items. One coarse range per worker, with 4 workers and 24 million items, was 2.6 times faster.

### B3. `asyncio-lifetimes` (pilot unit)

- **Learner can:** say who owns each task, and prove that none leaks.
- **Build:** ordered `run_all`, plus a small supervisor that keeps references to background tasks and reports their failures.
- **Diagnose:** interview exercise D3 as runnable code: unordered results and cancelled tasks nobody awaits.
- **Gate:** a hedged request: start a backup after a delay, return the first success, and cancel *and await* the loser.
- **Mutants:** results in completion order; loser cancelled but not awaited; swallowed `CancelledError`; background task without a reference.
- **Tools to teach:** `asyncio.run(..., debug=True)`, and `python -m asyncio ps PID` on 3.14 and later.

### B4. `cancellation-under-load`

- **Learner can:** keep a pipeline correct when it is cancelled at any moment.
- **Build:** extend `bounded_consume` to several workers with ordered results and a bounded reorder buffer.
- **Diagnose:** the original Project 2 bug. A transport raises `CancelledError`, `[1, 2]` returns only record 1, and one worker hangs. Take the code from `git show 88fe793:projects/02-resilient-async-pipeline/solution/src/resilient_pipeline/pipeline.py`.
- **Gate:** interview scenario CI3: 100,000 jobs, 32 in flight, retries, and duplicate delivery.
- **Contract technique:** the cancellation sweep from stage 1, plus a seeded load test. After every run: in-flight work never exceeded the limit, and `handled + failed + not started` equals `produced`.
- **Also teach:** `task.cancelling()` and `uncancel()`, `asyncio.timeout`, `shield` with cleanup, `Queue.shutdown` (3.13 and later) with a 3.12 path, and context propagation into executors.
- **Mutants:** unbounded reorder buffer; retry delay that ignores cancellation; sentinel that blocks on a full queue; source not closed.

### B5. `free-threading`

- **Learner can:** say what the GIL was hiding, and test for it.
- **Build:** make a check-then-act registry safe, then measure one thread against four on both builds.
- **Diagnose:** the stale request ID. On free-threaded builds, a pool created inside the first request returns that request's ID to every later one.
- **Gate:** audit a small module and list which operations need a lock and why, with one failing test per finding.
- **Known numbers:** an unlocked counter passed 40 of 40 runs on normal builds, but 6 of 40 on 3.14.8t and 3 of 40 on 3.13.16t.
- **CI:** race tests must *run* in the 3.14t job. On normal builds they skip with a stated reason, never silently.

## 6. Part C: the object model

Everything from dataclasses to ORMs rests on this. The old repo gave it 190 words.

### C1. `attribute-lookup`

- **Learner can:** predict the result of any `obj.name`.
- **Build:** write `lookup(obj, name)` in pure Python and match the interpreter. Hypothesis generates classes, and the contract compares the result with `getattr`.
- **Diagnose:** a proxy whose `__getattr__` recurses forever when the object is copied.
- **Gate:** the same for class attributes, where the metaclass takes part.
- **Mutants:** instance dictionary first; ignores `__getattr__`; ignores base classes. All three were rejected in a prototype on 3.12 and 3.15.

This reference passed 300 generated cases on both versions:

```python illustrative
# file: solutions/2-object-model/attribute-lookup/build.py
_MISSING = object()


def _in_mro(cls: type, name: str) -> object:
    for base in cls.__mro__:
        if name in base.__dict__:
            return base.__dict__[name]
    return _MISSING


def lookup(obj: object, name: str) -> object:
    """Reproduce default instance attribute lookup for objects that have a __dict__."""
    cls = type(obj)
    found = _in_mro(cls, name)
    getter = _MISSING if found is _MISSING else _in_mro(type(found), "__get__")
    is_data = found is not _MISSING and any(
        _in_mro(type(found), hook) is not _MISSING for hook in ("__set__", "__delete__")
    )
    if is_data and callable(getter):
        return getter(found, obj, cls)
    if name in obj.__dict__:
        return obj.__dict__[name]
    if callable(getter):
        return getter(found, obj, cls)
    if found is not _MISSING:
        return found
    hook = _in_mro(cls, "__getattr__")
    if callable(hook):
        return hook(obj, name)
    raise AttributeError(name)
```

Known limits to state in the lesson: it does not cover `__slots__`-only objects, a custom `__getattribute__`, or a descriptor whose `__get__` raises `AttributeError` before `__getattr__` runs. The last one is a good extension exercise.

### C2. `descriptors`

- **Learner can:** design a reusable attribute and explain why it beats `property` there.
- **Build:** three steps: a lazy attribute, a validated typed field, then a small mapper where `User.age > 30` builds a query expression.
- **Diagnose:** a field that shares one value across all instances, and a cache that keeps every instance alive.
- **Gate:** add change tracking to the mapper without breaking its public behaviour.
- **Mutants:** state on the descriptor; `None` never cached; strong-reference cache; the same descriptor used under two names.
- **Note:** `functools.cached_property` has no lock on 3.12 and later. Teach what that means for threads.

### C3. `operators-and-containers`

- **Learner can:** make a type that behaves properly with operators, containers and `match`.
- **Build:** a `Money` type and an immutable sequence type.
- **Diagnose:** a type that disappears from a set after a change, and a comparison that returns `False` where it should return `NotImplemented`.
- **Gate:** an interval type with ordering, membership and slicing, checked with Hypothesis laws.
- **Mutants:** no reflected operator; `__eq__` without `__hash__`; slice returns a plain list; raises instead of returning `NotImplemented`.
- **Also teach:** `__match_args__`, and `copy.replace` with `__replace__` (3.13 and later).

### C4. `class-creation`

- **Learner can:** choose the weakest tool that works, and defend the choice.
- **Build:** a small `@record` class decorator that reads annotations correctly on 3.12 through 3.15.
- **Diagnose:** a decorator that breaks on 3.14 because annotations are no longer evaluated early.
- **Gate:** the existing 6.2 gate: a function registry and a subclass registry, with reasons.
- **Mutants:** reads a base class's annotations by mistake; evaluates string annotations unsafely; registers before validating.
- **Also teach:** `__set_name__`, `__init_subclass__`, `__prepare__`, `annotationlib` (3.14 and later).

## 7. Part D: engineering

### D1. `typing`

- **Build:** a typed event bus where the handler's argument must match the event type.
- **Diagnose:** interview exercise D4 (a retry decorator that loses its types) as runnable code.
- **Gate:** type an untyped plugin API with variance, overloads and narrowing. It must *not* be the retry decorator, because that answer is published.
- **Contract technique:** the stage 1 static fixture. Lines that must be rejected carry `# type: ignore[code]`; strict mode fails if the ignore is unused.
- **Cover:** variance, `TypeIs` (3.13 and later), `Concatenate`, `TypedDict`, `Protocol`, and where `cast` hides a bug.

### D2. `packaging`

- **Build:** turn a loose script into a typed package with a command.
- **Diagnose:** five broken packages: a missing data file, a wrong entry point, an import that works only from the source folder, an undeclared dependency, and a wrong `requires-python`.
- **Gate:** ship a package whose tests pass against its installed wheel, on the oldest and newest supported Python.
- **Contract technique:** the isolated wheel run from stage 1, item F1.

### D3. `testing-and-debugging`

- **Build:** the learner writes the *tests*. The score is the number of supplied mutants their tests reject.
- **Diagnose:** a flaky test, a test that can never fail, and a hang to find with `faulthandler`.
- **Gate:** a Hypothesis state machine for a small cache that finds a planted bug.

### D4. `observability`

- **Build:** context-bound structured logs for a pipeline, without leaking values.
- **Diagnose:** a log line with the wrong request ID.
- **Gate:** given only logs, name the failing operation and the missing field that would have made it obvious.

## 8. Part E: semantics and diagnostics

1. **Rebuild the four `1-semantics` units** to the same format. Interview exercises D1, D2 and D5 become the `diagnose/` tasks for `names-and-calls`, `iteration` and `equality-and-hashing`. Give `errors-and-resources` a gate on exception groups and cleanup order.
2. **Stage diagnostics** in `assessment/diagnostics/`: 8 to 12 prediction questions and one short repair task for each of stages 1 to 4. The result names the first unit the learner should take.
3. **Restore the claims** about diagnostics that stage 1 removed from the docs, now that they are true.
4. **Remove** the old D1–D5 text and its diagnoses, so no answer is published next to its exercise.

## 9. Exit checks

1. `validate.py` passes on 3.12, 3.13, 3.14 and 3.15, and the test suite passes on 3.14t.
2. All 17 units meet the lesson standard, with contracts, mutants and a gate.
3. Every CPython or version-specific sentence in those units cites a claim ID, and every claim passes on every CI version.
4. `learn predict`, `check`, `gate` and `status` work on a fresh clone.
5. No lesson or public exercise contains the answer to a build, diagnose or gate task.
6. In a scratch clone, changing one expected value in a `claims.toml` makes CI fail.

## 10. If you must stop early

Stop between units, never inside one. The repo must pass `validate.py`. Update the table and the record below.

| Part | Status | Units finished | Notes |
|---|---|---|---|
| A foundations | done | `asyncio-lifetimes` (pilot) | Layout, claims, predictions, `learn.py` |
| B concurrency | done | all 5 | Contracts also proven on 3.14t |
| C object model | done | all 4 | |
| D engineering | done | all 4 | |
| E semantics and diagnostics | done | all 4, and 4 stage diagnostics | D1–D5 removed from `interview/` |

## 11. Handoff record (update at the end of every session)

- **Status:** done locally on 25 December 2026. All parts A to E are finished. Not done: GitHub CI has not run, because nothing has been committed or pushed.
- **Commit or branch at the end:** branch `stage-1-honest-checks`, on top of commit `21c9513`. The work of stages 1 and 2 is uncommitted in the working tree. `.git/stage-1-uncommitted.patch` holds the state at the end of stage 1, so that both stages can still be reviewed or committed separately: apply it to `21c9513` with `git apply`.
- **Next unfinished item:** none in this stage. Go on with `plan/3-later.md`.
- **Exit checks, with actual output:**
  1. "All curriculum validation passed." on 3.12.16, 3.13.18, 3.14.11 and 3.15.3. On free-threaded 3.14.11: "813 passed, 8 skipped". All skips need `mypy`, which that job does not install.
  2. All 17 units have a lesson, claims, questions, a build, a diagnose and a gate task: 51 contracts, plus 4 for the diagnostics, with 360 known mistakes in total. `check_labs.py --full` ran every test on every known mistake: "Checked 66 contracts against references, starters and mutants." The lessons have between 1,119 and 1,289 words without code, and 89 verified examples. Points 1, 2 (three examples, one failing) and the citations are checked by code. That a lesson covers every edge case, and says when not to use the technique, was checked by reading only, and by its author.
  3. `check_curriculum.py` now rejects every sentence about CPython or a version that cites no claim. All 49 claims pass on all five builds.
  4. All commands of the README were run in a clone of a throwaway commit, including a complete path through one unit.
  5. A script found no three identical lines of a reference in any lesson, brief, question or interview text. One leak of an idea was found by reading, and removed.
  6. A changed expected value, a changed answer, a removed citation and a solved starter were each reported, with exit code 1.
- **Changes to the unit format after the pilot, and why:**
  - Learners edit copies in `work/`, not the starters, so `check_labs.py` works in a clone where units have been solved. `--subject=work` tests them.
  - A submission can be a folder, for tasks that are a whole package.
  - A mutant names the tests that must reject it (`# rejected by: ...`). This shows that it fails for the intended reason.
  - `@pytest.mark.keeps` marks what broken code already does right. The starter must pass these tests, and fail all others.
  - Version keys can be combined: `"3.12, 3.13" = ...`.
  - `learn check` stops at the first failure, because a long list hid the useful line.
  - A fifth command, `learn diagnose <stage>`, runs the stage diagnostics.
- **Claims that turned out to be wrong:** three of my own assumptions, all found by running them. `asyncio.timeout()` does not raise if code inside swallows the cancellation. Whether `sorted()` notices a wrong comparison depends on the order of the list and on the Python version. Setuptools includes `py.typed` without being told. In this plan, nothing was wrong, but on 3.14.11t the unlocked counter passed 0 of 40 runs, not 6 as on 3.14.8t.
- **Changes from this plan, and why:**
  - A1: plain `mv` instead of `git mv`, which fails for files that stage 1 had deleted without staging. Git will detect the renames.
  - `build/` is ignored by default by `.gitignore`, Ruff and pytest. All three are configured now, and a test guards it.
  - B1: instead of the `Probe` from stage 1, `tests/concurrency.py` interferes at every line or bytecode instruction.
  - D1: usage files mark wrong lines with `# rejected` instead of an error code, because correct solutions give different codes.
  - `validate.py` runs its checks in parallel. Mutants run only the tests that they name; `--full` runs all of them.
  - R4 in `interview/retrieval/answers.md` no longer prints the signature, which was the answer to the typing diagnose task.
  - The seed values for opcodes and `gc.get_threshold()` are not used yet. They belong to units of stage 3.
- **Decisions the user made:** none were needed. Nothing was committed or pushed.
- **Anything stage 3 must know:**
  - `COURSE` in `tools/course_layout.py` lists all units in order, and `OLD_FORM` in `tools/check_curriculum.py` the ones that are not rebuilt. Remove a unit there when it is done.
  - CI2 and CI3 are used as gates. Project 2 contains the repaired version of the `cancellation-under-load` diagnose task, with comments, in `projects/02-resilient-async-pipeline/solution/`.
  - A full validation takes 5 to 6 minutes of CPU time per version, 75 seconds on 8 cores. How long the 4-core runners of GitHub need has not been measured.
  - Tests that build packages expect `bin/` in a virtual environment, so they work on Linux and macOS, not on Windows. Only Linux has been tested.
  - The packaging gate skips 3.12 or 3.15 if they are not installed. CI installs both.
  - Contracts with timing were made deterministic after failures under heavy load. If you add one, run it while the machine is busy.
