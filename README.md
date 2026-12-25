# Modern Python Mastery

A Python course in which code checks what you have learned. It is for developers who know the language and want to understand it: what really happens in a call, an attribute lookup, a race or a cancelled task, and how to build software that survives these things. At the end, you can answer a question with the source of CPython, defend a decision about performance with data, and change a published package without breaking its users.

In each unit you **predict** what short programs do, **build** something, **diagnose** broken code, and pass a **gate**: a new problem that uses the same ideas. Between the units, you ship one package in five releases.

## What you need

- Python 3.12 or later. Everything is tested on 3.12, 3.13, 3.14 and 3.15, and on the free-threaded builds of 3.14 and 3.15.
- **Linux.** Other systems are not tested. Most of the course should work on macOS; on Windows, use WSL.
- [`uv`](https://docs.astral.sh/uv/), and for the unit about native code a C compiler that is called `cc`.

```bash
uv sync --extra dev --python 3.15
```

## Find out where to begin

```bash
uv run python tools/learn.py diagnose 1-semantics
```

This asks about ten questions and gives you a short repair. Then it names the first unit of the stage in which something was missing. There is one for each of the stages `1-semantics`, `2-object-model`, `3-engineering` and `4-concurrency`. If you are new to all this, skip it and begin with the first unit of the [learning path](docs/learning-path.md).

## Work through a unit

```bash
uv run python tools/learn.py predict names-and-calls   # say what programs print
#  read course/1-semantics/names-and-calls/lesson.md
#  edit work/1-semantics/names-and-calls/build.py and diagnose.py
uv run python tools/learn.py check names-and-calls     # test your work
uv run python tools/learn.py gate names-and-calls      # the final problem
uv run python tools/learn.py status                    # how far you are
```

You edit copies in `work/`, which the tool creates for you. The docstrings in them state everything that is checked. Your progress is in `.learn/`. Git ignores both folders.

`check` and `gate` stop at the first problem. To see all of them, use the command that they print, for example:

```bash
uv run pytest --subject=work course/1-semantics/names-and-calls/build
```

The references are in `solutions/`. No lesson links to them, and no tool keeps you from reading them. A gate proves something only if you have not.

## Build something that lasts

```bash
uv run python tools/learn.py ship 1.0
```

After stage 3, you build a package, `streamforge`, and ship it. Four more releases follow. Each one starts from your own last one, and is tested against the clients of all earlier ones. See [system/](system/README.md).

The course ends with a [final defence](assessment/defence/brief.md): a change request against your own 2.0, tested by code and discussed with a reviewer.

## Practise against the clock

```bash
uv run python tools/learn.py practice                  # all tasks
uv run python tools/learn.py practice average-order    # begin one, and later test it
```

Broken code that you have never seen, a symptom, and 15 to 25 minutes. There are two for each stage, and four larger scenarios from the [interview track](interview/README.md).

## What is where

- `course/`: 24 units in six stages, all in the form described above.
- `system/`: `streamforge`, with the briefs, contracts and clients of its releases.
- `assessment/`: the diagnostics, the tasks against the clock, and the final defence.
- `solutions/`: references for everything.
- `interview/`: optional prompts, design reviews and scenarios.
- `docs/`: learning path, competencies, rubrics, version policy, performance reports, and the guide for authors.
- `tools/`: the learner's command and all checks.

## Check the repository

```bash
uv run python tools/validate.py
```

This runs every check, and needs about three minutes on 8 cores. Solving a unit does not affect it. What the course promises, and which check stands behind it:

| Promise | Check |
|---|---|
| Statements about versions and CPython are true on every supported version | `check_claims.py` runs a probe for each |
| The answers to the prediction questions are right | `check_predictions.py` runs them |
| Examples marked `verified` work | `check_examples.py` runs them |
| Contracts accept the references, and reject the untouched starters and known mistakes | `check_labs.py` |
| Old clients of `streamforge` work with every later release, except for what was announced | `check_system.py` prints the table |
| References and contracts have correct types | `check_typing.py`, with strict mypy |
| Lessons have their parts, statements are cited, links lead somewhere | `check_curriculum.py` |
| Conclusions in performance reports follow from raw data | `check_report.py`, inside the contracts |
| References to the source of CPython are right | `check_sources.py`; needs the network, so it runs once a week in CI |

`tools/audit_contracts.py` helps authors to find holes in contracts. It is not a part of `validate.py`, because its findings need a person.

What no check can tell you is in the [rubrics](docs/assessment-rubrics.md).
