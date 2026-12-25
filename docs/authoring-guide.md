# Authoring guide

A unit teaches something a learner can *do*, and code checks that they can do it.

All units follow the format below. The releases in `system/` have a section of their own.

## The unit format

```text
course/<stage>/<unit>/
  lesson.md        the text
  claims.toml      every statement that depends on the Python version, with a probe
  predict.toml     questions answered before running code
  build/           starter.py, contract/, mutants/
  diagnose/        the same, but the starter is broken code with a symptom
  gate/            the same, plus brief.md
solutions/<stage>/<unit>/{build,diagnose,gate}.py
```

If the task is a whole package or a C file instead of one Python file, use folders: `starter/`, `mutants/<name>/` and `solutions/<stage>/<unit>/build/`. Leave out `diagnose/` if the unit does not need it.

Learners edit copies in `work/`, which `tools/learn.py` creates. Starters in `course/` stay untouched. Nothing in `course/` may point to `solutions/`.

## Lessons

`tools/check_curriculum.py` checks the headings and counts the examples. A reviewer checks the rest:

1. It states the mental model in plain words, then shows where it stops being true.
2. It has at least three worked examples. One of them fails, under a heading that starts with `### Fails:`, and the text explains why.
3. It covers every edge case that the unit's contracts test, without showing the answer. Teach the same idea on a different problem.
4. It says when *not* to use the technique, and what to use instead.
5. It marks statements as language, library, CPython or ecosystem, and cites a claim for everything that depends on the version.

Use a `python verified` fence only for a self-contained block that CI can run. Use `python illustrative` for fragments. Any other Python fence is an error.

Name the interpreter, the platform and the date next to every measurement. If a gate asks for a conclusion about speed or memory, let the learner hand in a [performance report](performance-reports.md), which `tools/check_report.py` checks.

The introduction, before `## The model`, says how statements are marked. After it, every sentence that mentions CPython or a version must cite a claim; the check fails otherwise. The examples in the typing lesson are also checked by strict `mypy`.

## Claims

```toml
[[claim]]
id = "asyncio.taskgroup.cancel-method"
statement = "TaskGroup.cancel() exists from 3.15."
category = "stdlib"      # language, stdlib, cpython, ecosystem or historical
source = "https://docs.python.org/3/library/asyncio-task.html#asyncio.TaskGroup"
imports = ["asyncio"]
probe = "hasattr(asyncio.TaskGroup, 'cancel')"

[claim.expect]
"3.12, 3.13, 3.14, 3.14t" = false
"3.15, 3.15t" = true
```

- `probe` is one expression. It runs in a fresh interpreter, after the optional `setup` code. Tuples compare as lists.
- `expect` needs an entry for every version in CI. A new Python version therefore fails until somebody has reviewed every claim. `t` marks the free-threaded build.
- Add `platform = "linux"` if the result depends on the operating system.
- Cite a claim in the lesson as `[claim:asyncio.taskgroup.cancel-method]`. Unknown IDs and claims that nobody cites are errors.

- A claim of the category `cpython` also says where CPython does it, with `tag`, `path` and `symbol`, for example `v3.15.3`, `Python/gc.c` and `gc_select_generation`. `tools/check_sources.py` downloads the file and looks for the symbol. It needs the network, so a scheduled job runs it, not `validate.py`.

Observe first, then write the statement. `tools/check_claims.py` runs all probes.

Links to the source of CPython always name a release tag, never `main`. `check_sources.py` rejects anything else. If a gate asks for places in the source, `gate/contract/sources.toml` contains the answers with their line numbers, which are checked in the same way.

## Prediction questions

Each question in `predict.toml` has an `id`, `code`, `answer` and `explain`. The code prints exactly one line. The answer is that line, or a table from versions to lines, as in claims. `tools/check_predictions.py` runs them all. Ask about things that people get wrong, and explain the reason, not the output.

## Contracts

A contract is an ordinary pytest file. Its tests take `subject`, the submission as a module, or `subject_path`, its path.

```bash
uv run pytest --subject=work <unit>/build       # the learner's copy
uv run pytest --subject=solution <unit>/build   # the reference; this is the default
uv run pytest --subject=mutants <unit>/build    # known-wrong code; every mutant must fail
```

`tools/check_labs.py` enforces these rules. Pass it a folder to check only that part. Mutants run only the tests that they name. When you write a contract, run it once with `--full`, which runs all tests on every mutant.

1. The reference passes every test.
2. The untouched starter fails every test. Mark a test with `@pytest.mark.keeps` if the starter already does what it checks, as in broken code that is partly right. The starter must then pass that test.
3. Every mutant fails the tests that it names in its first lines: `# rejected by: test_name`. This shows that it fails for the intended reason and not because of a crash. A mutant that is a folder has this line in `rejected-by.txt`.

The starter's docstrings or the brief state everything that the contract checks. A learner must never have to read a test to discover a requirement.

When you write a contract:

- Save each wrong solution you can think of as a mutant, named after its mistake. Keep the rest of it correct.
- Name the exact exception in `pytest.raises`, or raise a private one from the test. `Exception` and `RuntimeError` also match the starter's `NotImplementedError`.
- Force the bad case instead of hoping for it: control the interleaving, cancel at every possible point, or count the calls.
- Bound every wait with a timeout, because a wrong submission may hang. `check_labs.py --full` rejects a test that needs more than 15 seconds for a wrong submission.
- `tests/concurrency.py` has the tools for this. `in_thread` and `within` run something that may hang, or that ignores cancellation. `look_at_every_line` lets a second thread look at the shared state before each line of the submission. `interfere_at_every_step` starts again for every bytecode instruction and lets a second thread act just before it, which finds races that can happen only once.
- A race that needs real parallelism runs in the free-threaded CI job. On other builds, skip it with a reason.
- `tests/native.py` compiles C code, with warnings as errors, with the address sanitizer, or so that the n-th allocation fails. Always use compiled code in a process of its own, which may crash.
- If a test replaces a standard-library function, do it in a fixture that comes before `subject`, so that submissions that import the function by name are covered too.

When a contract is done, look for what you have not thought of:

```bash
uv run python tools/audit_contracts.py <folder> --count 10
```

It makes small random changes to the reference and reports those that the contract accepts. Look at each. Many change nothing that anybody could notice, such as the size of a buffer. The others are holes: write a better test, and keep the change as a mutant. Better still, ask somebody who has not written the contract to submit three wrong answers.

## Stage diagnostics

`assessment/diagnostics/<stage>/` has a `questions.toml` with 8 to 12 questions and a folder `repair/` with a starter, a contract and mutants. The questions have the same form as in a unit, plus `unit`, the unit that teaches the answer. Every unit of the stage needs at least two. They must not repeat the questions of the units. `learn.py diagnose` names the first unit with a wrong answer. References are in `solutions/assessment/diagnostics/`.

## Tasks against the clock, and scenarios

`assessment/timed/<stage>/<name>/` has broken code with a symptom, a contract and mutants. The docstring of the starter begins with `Time: 20 minutes.` and says everything that must hold. Each stage needs two. Use code that looks like that of a stranger, and an error whose cause is not where the symptom is. `interview/scenarios/<name>/` has the same form without a time limit. `learn.py practice` runs both. References are in `solutions/assessment/timed/` and `solutions/interview/scenarios/`.

`assessment/defence/` is one more release of `streamforge`, and works like those in `system/`.

## References

Reference code uses modern annotations, owns its resources explicitly, and explains alternatives and their costs. For a diagnose task it names the causes, not only the repair.

## Releases

`system/<release>/` has a `brief.md`, a `contract/`, `mutants/` and `client_tests/`. The reference is a complete project in `solutions/system/<release>/`. The starter of a release is the reference of the one before.

- Contracts use the fixtures `package`, the submission installed from its wheel, and `library`, the package imported from there. `tests/releases.py` has the helpers.
- A mutant contains only the files that differ from the reference. An empty file with the suffix `.removed` says that a file is missing.
- `client_tests/` never change once their release is done, and use public names only. If a later major release breaks one on purpose, name the test in `contract/breaks.toml` of that release. `tools/check_system.py` compares both.
